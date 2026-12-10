use serde_json::{json, Value};
use std::io::Write;
use std::process::{Command, Output, Stdio};

fn invoke(operation: &str, input: &[u8]) -> Output {
    let mut child = Command::new(env!("CARGO_BIN_EXE_bhgman-spirit"))
        .arg(operation)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    child.stdin.take().unwrap().write_all(input).unwrap();
    child.wait_with_output().unwrap()
}

#[test]
fn restart_observes_the_file_without_rewriting_it() {
    let output = invoke("recover-file", b"");
    assert!(
        output.status.success(),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    let result: Value = serde_json::from_slice(&output.stdout).unwrap();
    assert_eq!(
        result,
        json!({"case":"after-create","policy":"inspect-file","first":1,
                              "resumed":0,"outcome":"recovered","content":"expected"})
    );
}

#[test]
fn rejects_input_before_recovery_and_enforces_the_byte_limit() {
    let mut at_limit = br#"{"name":"x","passed":1,"failed":0}"#.to_vec();
    at_limit.resize(65536, b' ');
    assert!(invoke("check-report", &at_limit).status.success());
    at_limit.push(b' ');
    for (op, data) in [
        ("check-report", at_limit.as_slice()),
        ("recover-file", b"x"),
    ] {
        let result = invoke(op, data);
        assert!(!result.status.success());
        assert!(result.stdout.is_empty());
        assert!(serde_json::from_slice::<Value>(&result.stderr).unwrap()["error"].is_string());
    }
}
