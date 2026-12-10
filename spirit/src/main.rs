use serde_json::{json, value::RawValue, Number, Value};
use std::{
    collections::BTreeMap,
    env,
    error::Error,
    io::{self, IsTerminal, Read},
    process,
};

mod recovery;

type Result<T> = std::result::Result<T, Box<dyn Error>>;

fn count(raw: &RawValue) -> Result<Number> {
    let digits = raw.get();
    if digits == "-0" {
        return Ok(0.into());
    }
    // Match the registered Python profile's decimal integer input limit.
    if digits.len() > 4300 || !digits.bytes().all(|c| c.is_ascii_digit()) {
        return Err("expected a nonnegative integer".into());
    }
    Ok(digits.parse()?)
}

fn check_report(input: &[u8]) -> Result<Value> {
    // The reference JSON decoder keeps the last occurrence of an object key.
    let fields: BTreeMap<String, &RawValue> = serde_json::from_slice(input)?;
    if fields.len() != 3 {
        return Err("expected exactly name, passed and failed".into());
    }
    let field = |key| fields.get(key).copied().ok_or("missing report field");
    let name: String = serde_json::from_str(field("name")?.get())?;
    if name.is_empty() {
        return Err("name must be a nonempty string".into());
    }
    Ok(
        json!({"name": name, "passed": count(field("passed")?)?, "failed": count(field("failed")?)?}),
    )
}

fn run() -> Result<()> {
    let revision = option_env!("BHGMAN_SPIRIT_BUILD_REVISION").unwrap_or("working-tree");
    if let Some(expected) = env::var_os("BHGMAN_SPIRIT_EXPECT_REVISION") {
        if expected != revision {
            return Err("spirit binary does not match the requested source revision".into());
        }
    }
    let mut args = env::args().skip(1);
    let command = args.next().unwrap_or_default();
    if args.next().is_some() {
        return Err("expected one operation".into());
    }
    match command.as_str() {
        "--version" => {
            println!("bhgman-spirit {} {revision}", env!("CARGO_PKG_VERSION"));
            return Ok(());
        }
        "--help" | "-h" => {
            println!("bhgman-spirit check-report|recover-file\nRead up to 65536 bytes from stdin and write one JSON observation.");
            return Ok(());
        }
        "--after-create" | "--resume" => return recovery::worker(command == "--after-create"),
        "check-report" | "recover-file" => {}
        _ => return Err("expected check-report or recover-file (see --help)".into()),
    }
    let mut input = Vec::new();
    let stdin = io::stdin();
    if stdin.is_terminal() {
        if command == "check-report" {
            return Err("supply a UTF-8 report on stdin".into());
        }
    } else {
        stdin.take(65537).read_to_end(&mut input)?;
    }
    if input.len() > 65536 {
        return Err("input exceeds 65536 bytes".into());
    }
    let observation = match command.as_str() {
        "check-report" => check_report(&input)?,
        _ if input.is_empty() => recovery::observe()?,
        _ => return Err("recover-file takes no input".into()),
    };
    println!("{}", observation);
    Ok(())
}

fn main() {
    if let Err(error) = run() {
        eprintln!("{}", json!({"error": error.to_string()}));
        process::exit(1);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn report_preserves_counts_and_has_no_acceptance_threshold() {
        let large = "123456789012345678901234567890123456789";
        let input = format!(r#"{{"name":"통합","passed":{large},"failed":-0}}"#);
        let result = check_report(input.as_bytes()).unwrap();
        assert_eq!(result["name"], "통합");
        assert_eq!(result["passed"].to_string(), large);
        assert_eq!(result["failed"], 0);
    }

    #[test]
    fn invalid_counts_and_fields_are_errors() {
        for token in ["true", "-1", "0.0", "1e2", r#""1""#, "{}", "[]", "null"] {
            let input = format!(r#"{{"name":"unit","passed":{token},"failed":0}}"#);
            assert!(check_report(input.as_bytes()).is_err(), "{token}");
        }
        for input in [
            r#"{"name":"","passed":1,"failed":0}"#,
            r#"{"name":"unit","passed":1}"#,
            r#"{"name":"unit","passed":1,"failed":0,"other":1}"#,
            "[]",
        ] {
            assert!(check_report(input.as_bytes()).is_err());
        }
    }
}
