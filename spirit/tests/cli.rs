use serde_json::{json, Value};
use std::io::Write;
use std::process::{Command, Output, Stdio};

fn invoke(operation: &str, input: &[u8]) -> Output {
    invoke_with(
        Command::new(env!("CARGO_BIN_EXE_bhgman-spirit")),
        operation,
        input,
    )
}

fn invoke_with(mut command: Command, operation: &str, input: &[u8]) -> Output {
    let mut child = command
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

#[test]
fn comparison_keeps_the_reference_normalization_and_scores() {
    for (actual, expected, matched) in [
        ("\u{1c}\u{a0}OK!\u{a0}", "OK", true),
        ("", "?!", true),
        ("ok", "OK", false),
        ("A  B", "A B", false),
        ("답。", "답", false),
        ("!\u{a0}OK!", "OK", false),
    ] {
        let input = json!({"actual":actual, "expected":expected}).to_string();
        let out = invoke("compare-output", input.as_bytes());
        assert!(out.status.success());
        assert_eq!(
            serde_json::from_slice::<Value>(&out.stdout).unwrap(),
            json!({"matches":matched, "score": if matched {"C"} else {"I"}})
        );
    }
    for (input, matched) in [
        (
            br#"{"actual":"\ud800!","expected":"\ud800"}"#.as_slice(),
            true,
        ),
        (
            br#"{"actual":"\ud800","expected":"\ud801"}"#.as_slice(),
            false,
        ),
        (
            br#"{"actual":7,"actual":"OK","expected":"OK"}"#.as_slice(),
            true,
        ),
    ] {
        let out = invoke("compare-output", input);
        assert!(
            out.status.success(),
            "{}",
            String::from_utf8_lossy(&out.stderr)
        );
        assert_eq!(
            serde_json::from_slice::<Value>(&out.stdout).unwrap()["matches"],
            matched
        );
    }
    for input in [
        r#"{"actual":"a"}"#,
        r#"{"actual":[],"expected":""}"#,
        r#"{"actual":"a","expected":"a","extra":1}"#,
        "[]",
    ] {
        let out = invoke("compare-output", input.as_bytes());
        assert!(!out.status.success());
        assert!(out.stdout.is_empty());
    }
}

#[test]
fn todo_search_returns_each_matching_line_once_with_its_number() {
    let out = invoke(
        "find-todos",
        "todo\n  TODO 작업 TODO  \n완료\nTODO".as_bytes(),
    );
    assert!(out.status.success());
    assert_eq!(
        serde_json::from_slice::<Value>(&out.stdout).unwrap(),
        json!({"matches":[{"line":2,"text":"  TODO 작업 TODO  "},{"line":4,"text":"TODO"}]})
    );
    let empty = invoke("find-todos", b"todo");
    assert!(empty.status.success());
    assert_eq!(
        serde_json::from_slice::<Value>(&empty.stdout).unwrap(),
        json!({"matches":[]})
    );
    assert!(!invoke("find-todos", &[0xff]).status.success());
}

#[test]
fn missing_ripgrep_uses_universal_newlines() {
    let mut command = Command::new(env!("CARGO_BIN_EXE_bhgman-spirit"));
    command.env("PATH", "");
    let out = invoke_with(command, "find-todos", b"skip\rTODO one\r\nTODO two");
    assert!(out.status.success());
    assert_eq!(
        serde_json::from_slice::<Value>(&out.stdout).unwrap(),
        json!({"matches":[{"line":2,"text":"TODO one"},{"line":3,"text":"TODO two"}]})
    );
}
