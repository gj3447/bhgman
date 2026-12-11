//! Read-only projection of the registered catalog and Trinity domain graphs.
use oxigraph::{
    io::RdfFormat,
    model::Term,
    sparql::{QueryResults, SparqlEvaluator},
    store::Store,
};
use serde_json::{Map, Value, json};
use sha2::{Digest, Sha256};
use std::{env, error::Error, fs::File, io::Read, path::Path, process::ExitCode};

type Result<T> = std::result::Result<T, Box<dyn Error>>;

const MAX_GRAPH: u64 = 16 * 1024 * 1024;
const MAX_QUERY: u64 = 65536;
const MAX_ROWS: usize = 1000;
// Only these local SELECTs go to the native evaluator. Other revisions use the
// reference parser and its SELECT/ASK, SERVICE and FROM checks.
const CATALOG_QUERIES: [&str; 2] = [
    "34b31ecb57e02725deb07274373e3e88c74b3541ff9d873abccb0e6e6c38a509",
    "e5b664ee4edcd7bc422046dd074e6c781376635d6e3d8d24a05ef7ecbe0fadd1",
];
const DOMAIN_QUERY: &str = "9835cd9114a2aebe506c7804f6084a21c28b209867e6e961ddb72a6f61eadb2f";
// This shapes graph has also passed the reference engine's meta-SHACL check.
// A new shapes graph must go through that check, including its embedded queries.
const DOMAIN_SHAPES: &str = "af2c913312287872d2c42e20b636deadb8500dce0e4702ddd19acb170e5c5281";
const REFERENCE_REQUIRED: u8 = 3;

fn read_input(path: &Path, limit: u64) -> Result<Vec<u8>> {
    use rustix::fs::{Mode, OFlags, open};
    let flags = OFlags::RDONLY | OFlags::NONBLOCK | OFlags::NOFOLLOW | OFlags::CLOEXEC;
    let file = File::from(open(path, flags, Mode::empty())?);
    let meta = file.metadata()?;
    if !meta.is_file() || meta.len() > limit {
        return Err("input must be a bounded regular file".into());
    }
    let mut bytes = Vec::new();
    file.take(limit + 1).read_to_end(&mut bytes)?;
    if bytes.len() as u64 > limit {
        return Err("input exceeds byte limit".into());
    }
    Ok(bytes)
}

fn digest(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

fn validate(data: &[u8], shapes: &[u8]) -> Result<()> {
    let dataset =
        purrdf_shapes::text_ingest::parse_turtle_to_dataset(std::str::from_utf8(data)?, None)
            .map_err(|errors| errors.join("\n"))?;
    let mut shapes = purrdf_shapes::engine::parse_shapes(std::str::from_utf8(shapes)?, None)?;
    // In the reference validator '$' also matches immediately before one final LF.
    // Translate the two pinned hex patterns in the validation plan, not the RDF values.
    for shape in &mut shapes.node_shapes {
        for property in &mut shape.property_shapes {
            for constraint in &mut property.constraints {
                if let purrdf_shapes::shapes::Constraint::Pattern {
                    regex, flags: None, ..
                } = constraint
                    && matches!(regex.as_str(), "^[0-9a-f]{40}$" | "^[0-9a-f]{64}$")
                {
                    regex.pop();
                    regex.push_str("\n?$");
                }
            }
        }
    }
    let report = purrdf_shapes::engine::validate_dataset(&dataset, &shapes)?;
    if !report.conforms {
        let mut message = String::from("Conforms: False");
        message.push_str(&format!(" ({} violations)", report.results.len()));
        for issue in report.results.iter().take(8) {
            message.push_str(&format!(
                "\n{}: {}",
                issue.focus_node, issue.source_constraint_component
            ));
            if let Some(path) = &issue.result_path {
                message.push_str(&format!(" at {path}"));
            }
            if let Some(detail) = &issue.message {
                message.push_str(&format!(" — {detail}"));
            }
        }
        return Err(message.into());
    }
    Ok(())
}

fn encode(term: Option<&Term>) -> Value {
    match term {
        None => Value::Null,
        Some(Term::NamedNode(node)) => json!({"type":"uri","value":node.as_str()}),
        Some(Term::BlankNode(node)) => json!({"type":"bnode","value":node.as_str()}),
        Some(Term::Literal(lit)) => {
            let mut term = json!({"type":"literal","value":lit.value()});
            if let Some(lang) = lit.language() {
                term["xml:lang"] = json!(lang);
            } else {
                term["datatype"] = json!(lit.datatype().as_str());
            }
            term
        }
    }
}

fn select(data: &[u8], query: &[u8]) -> Result<Value> {
    let store = Store::new()?;
    store.load_from_slice(RdfFormat::Turtle, data)?;
    let result = SparqlEvaluator::new()
        .parse_query(std::str::from_utf8(query)?)?
        .on_store(&store)
        .execute()?;
    let QueryResults::Solutions(solutions) = result else {
        return Err("expected SELECT solutions".into());
    };
    let variables = solutions.variables().to_vec();
    let mut rows = Vec::new();
    for solution in solutions {
        let solution = solution?;
        if rows.len() == MAX_ROWS {
            return Err("query exceeds 1000 rows".into());
        }
        let mut row = Map::new();
        for var in &variables {
            row.insert(var.as_str().to_owned(), encode(solution.get(var.as_str())));
        }
        rows.push(row);
    }
    let names: Vec<_> = variables.iter().map(|v| v.as_str()).collect();
    Ok(json!({"variables":names,"rows":rows}))
}

fn run() -> Result<ExitCode> {
    let revision = option_env!("BHGMAN_SPIRIT_BUILD_REVISION").unwrap_or("working-tree");
    if env::var_os("BHGMAN_SPIRIT_EXPECT_REVISION").is_some_and(|v| v != revision) {
        return Err("graph binary does not match the requested source revision".into());
    }
    let args: Vec<_> = env::args_os().skip(1).collect();
    if args.len() == 1 && args[0] == "--version" {
        println!(
            "bhgman-spirit-graph {} {revision}",
            env!("CARGO_PKG_VERSION")
        );
        return Ok(ExitCode::SUCCESS);
    }
    if args.len() == 1 && args[0] == "--help" {
        println!(
            "bhgman-spirit-graph DATA.ttl SELECT.rq [DOMAIN-SHAPES.ttl]\nExit 3 requests the reference engine for unregistered inputs."
        );
        return Ok(ExitCode::SUCCESS);
    }
    if !(2..=3).contains(&args.len()) {
        return Err("expected DATA.ttl SELECT.rq [DOMAIN-SHAPES.ttl]".into());
    }
    let query = read_input(Path::new(&args[1]), MAX_QUERY)?;
    let query_hash = digest(&query);
    let shapes = if let Some(path) = args.get(2) {
        let bytes = read_input(Path::new(path), MAX_GRAPH)?;
        if query_hash != DOMAIN_QUERY || digest(&bytes) != DOMAIN_SHAPES {
            return Ok(ExitCode::from(REFERENCE_REQUIRED));
        }
        Some(bytes)
    } else {
        if !CATALOG_QUERIES.contains(&query_hash.as_str()) {
            return Ok(ExitCode::from(REFERENCE_REQUIRED));
        }
        None
    };
    let data = read_input(Path::new(&args[0]), MAX_GRAPH)?;
    if let Some(bytes) = shapes {
        validate(&data, &bytes)?;
    }
    println!("{}", select(&data, &query)?);
    Ok(ExitCode::SUCCESS)
}

fn main() -> ExitCode {
    run().unwrap_or_else(|error| {
        eprintln!("{}", json!({"error":error.to_string()}));
        ExitCode::FAILURE
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn select_preserves_rdf_terms_and_unbound_variables() {
        let data = br#"@prefix x: <urn:x:> . x:tool x:label "tool"@en ; x:count 2 ; x:node [ ] ."#;
        let query = b"SELECT ?tool ?label ?n ?b ?missing WHERE { ?tool <urn:x:label> ?label ; <urn:x:count> ?n ; <urn:x:node> ?b }";
        let result = select(data, query).unwrap();
        let row = &result["rows"][0];
        assert_eq!(
            result["variables"],
            json!(["tool", "label", "n", "b", "missing"])
        );
        assert_eq!(row["tool"], json!({"type":"uri", "value":"urn:x:tool"}));
        assert_eq!(
            row["label"],
            json!({"type":"literal", "value":"tool", "xml:lang":"en"})
        );
        assert_eq!(
            row["n"]["datatype"],
            "http://www.w3.org/2001/XMLSchema#integer"
        );
        assert_eq!(row["b"]["type"], "bnode");
        assert_eq!(row.get("missing"), Some(&Value::Null));
    }

    #[test]
    fn too_many_rows_fail_without_returning_a_partial_projection() {
        let values = (0..=MAX_ROWS)
            .map(|n| n.to_string())
            .collect::<Vec<_>>()
            .join(" ");
        let query = format!("SELECT ?n WHERE {{ VALUES ?n {{ {values} }} }}");
        assert!(
            select(b"", query.as_bytes())
                .unwrap_err()
                .to_string()
                .contains("1000")
        );
    }
}
