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
// Reviewed local SELECTs and their accepted shapes graphs (including composed owner profiles).
const PROFILES: &[(&str, &[&str])] = &[
    // agent-os-research
    (
        "8b9ab25ae24af613f95de88d517aa98094896f7072e4753564b2d7aeb829bbe6",
        &["fe304083170b642b6418d533c8c09287bbb755c28fd3c089c56b1cd0869ed7a7"],
    ),
    // altitude-work
    (
        "913d310bf5a534b39a323886acd73bfbe2a5d13ecfccef5de16709dd630ce9fb",
        &["81d35beff8e175b9bb50dbb5649154aa80c01043bd2b6d9225f5d61c9ca92d0e"],
    ),
    // app-919
    (
        "440ea6d46479fdbbafce7ed1cfc53d3fee4c2c5399bb66b586c8ad04a3334f16",
        &["99f0f5ac8c4b7303910d0f420f72394afc00aae41d4fdbe595d8cebd759b537f"],
    ),
    // bhg-native
    (
        "b2ba8b1e187be8932547ba26526f5fc7bee1b756aec9cdb57634e79e94b41308",
        &["2c95139bf087643b320801a3c52bd43ffa0c36bb53cc49c7b7c4d038c0743297"],
    ),
    // gyro
    (
        "a61975bb7f5abbce196c3d9862c39f739ad14ecb62ac9b45fb7e7e7ad172b9cd",
        &[
            "7b7e98cbdb0d4a8a32fab24550758f4ce991f580c6b6bf4948c1b4219f82378c",
            "40723e2130a78f4c52f0ece2e278b42ab390a54054a34dbea5d17a3bf3a480dd",
        ],
    ),
    // mos-development
    (
        "af593c7e592539aa5b907f036aae033bff901df37f780fef21af3e9b95862ebd",
        &[
            "0cd9c3297887ef8e0e5d922ba3880a07e905d15de03e442d5be276fd20c2ddde",
            "07587f2e2a487ab1b17d3904a419d2d98603562492c05fe18ffcb6bfbe0ad4a6",
        ],
    ),
    // philosophy
    (
        "cf4ecb976898ec468288172b5cba321a653e1a2e17f5ff6a7be6c5140da6c24f",
        &["5095328c1743126957fd655b6f432f81ddc02847a46fbae4bc804ac568f6f45c"],
    ),
    // space-boundary
    (
        "defc56ded0a48aced918bfad9ed99e0d70d71c55ee9d69c3d674d46cace03d61",
        &["fbbdddb450283a1cbc0fd2c63e2b85af35ddcdb182c39644f29196e39187e533"],
    ),
    // trinity-domain
    (
        "9835cd9114a2aebe506c7804f6084a21c28b209867e6e961ddb72a6f61eadb2f",
        &["af2c913312287872d2c42e20b636deadb8500dce0e4702ddd19acb170e5c5281"],
    ),
];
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

// Preserve Python's end-of-string and Unicode whitespace semantics in the registered patterns.
fn reference_constraints(constraints: &mut [purrdf_shapes::shapes::Constraint]) {
    use purrdf_shapes::shapes::Constraint::*;
    for constraint in constraints {
        match constraint {
            Pattern {
                regex, flags: None, ..
            } => {
                if regex.ends_with('$') {
                    regex.pop();
                    regex.push_str("\n?$");
                }
                if regex == r"\S" {
                    *regex = "[^\t-\r\u{1c}-\u{20}\u{85}\u{a0}\u{1680}\u{2000}-\u{200a}\u{2028}\u{2029}\u{202f}\u{205f}\u{3000}]".to_owned();
                }
            }
            Node(shape) | Not(shape) => reference_shape(shape),
            And(shapes) | Or(shapes) | Xone(shapes) => shapes.iter_mut().for_each(reference_shape),
            QualifiedValueShape {
                shape, siblings, ..
            } => {
                reference_shape(shape);
                siblings.iter_mut().for_each(reference_shape);
            }
            _ => {}
        }
    }
}

fn reference_property(property: &mut purrdf_shapes::shapes::PropertyShape) {
    reference_constraints(&mut property.constraints);
    property
        .property_shapes
        .iter_mut()
        .for_each(reference_property);
}

fn reference_shape(shape: &mut purrdf_shapes::shapes::Shape) {
    reference_constraints(&mut shape.constraints);
    shape
        .property_shapes
        .iter_mut()
        .for_each(reference_property);
}

fn validate(data: &[u8], shapes: &[u8]) -> Result<()> {
    let dataset =
        purrdf_shapes::text_ingest::parse_turtle_to_dataset(std::str::from_utf8(data)?, None)
            .map_err(|errors| errors.join("\n"))?;
    let mut shapes = purrdf_shapes::engine::parse_shapes(std::str::from_utf8(shapes)?, None)?;
    for shape in &mut shapes.node_shapes {
        reference_shape(shape);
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
            "bhgman-spirit-graph DATA.ttl SELECT.rq [SHAPES.ttl]\nbhgman-spirit-graph --validate DATA.ttl SHAPES.ttl\nExit 3 requests the reference engine for unregistered inputs."
        );
        return Ok(ExitCode::SUCCESS);
    }
    if args.len() == 3 && args[0] == "--validate" {
        let shapes = read_input(Path::new(&args[2]), MAX_GRAPH)?;
        let hash = digest(&shapes);
        if !PROFILES
            .iter()
            .any(|(_, allowed)| allowed.contains(&hash.as_str()))
        {
            return Ok(ExitCode::from(REFERENCE_REQUIRED));
        }
        validate(&read_input(Path::new(&args[1]), MAX_GRAPH)?, &shapes)?;
        println!("{}", json!({"conformant":true}));
        return Ok(ExitCode::SUCCESS);
    }
    if !(2..=3).contains(&args.len()) {
        return Err("expected DATA.ttl SELECT.rq [SHAPES.ttl]".into());
    }
    let query = read_input(Path::new(&args[1]), MAX_QUERY)?;
    let query_hash = digest(&query);
    let profile = PROFILES.iter().find(|(hash, _)| *hash == query_hash);
    let shapes = if let Some(path) = args.get(2) {
        let bytes = read_input(Path::new(path), MAX_GRAPH)?;
        if !profile.is_some_and(|(_, allowed)| allowed.contains(&digest(&bytes).as_str())) {
            return Ok(ExitCode::from(REFERENCE_REQUIRED));
        }
        Some(bytes)
    } else {
        if profile.is_none() && !CATALOG_QUERIES.contains(&query_hash.as_str()) {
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
    fn nested_text_shapes_follow_reference_whitespace_and_anchor_rules() {
        let shapes = br#"@prefix sh: <http://www.w3.org/ns/shacl#> .
            <urn:entry> a sh:NodeShape ; sh:targetNode <urn:target> ;
                sh:property [ sh:path <urn:text> ; sh:node <urn:word> ] ;
                sh:property [ sh:path <urn:pin> ; sh:node <urn:hash> ] .
            <urn:word> a sh:NodeShape ; sh:pattern "\\S" .
            <urn:hash> a sh:NodeShape ; sh:pattern "^[a-f0-9]{40}$" ."#;
        let graph = |text: &str, tail: &str| {
            format!(
                "<urn:target> <urn:text> {}; <urn:pin> {} .",
                json!(text),
                json!(format!("{}{tail}", "a".repeat(40)))
            )
        };
        assert!(validate(graph(" 한글 ", "\n").as_bytes(), shapes).is_ok());
        for space in ["\u{1c}", "\u{85}", "\u{a0}", "\u{2007}", "\u{3000}"] {
            // These characters may be escaped in JSON; the escapes also denote them in Turtle.
            assert!(
                validate(graph(space, "").as_bytes(), shapes)
                    .unwrap_err()
                    .to_string()
                    .contains("Conforms: False")
            );
        }
        assert!(validate(graph("한글", "\n\n").as_bytes(), shapes).is_err());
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
