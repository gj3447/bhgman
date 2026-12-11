use serde_json::{Value, json};
use std::io::Write;
use std::process::{Command, Output, Stdio};

fn invoke(data: &[u8], path: Option<&str>) -> Output {
    let mut command = Command::new(env!("CARGO_BIN_EXE_bhgman-spirit-temporal"));
    if let Some(path) = path {
        command.env("PATH", path);
    }
    let mut child = command
        .arg("workflow-metrics")
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .unwrap();
    child.stdin.take().unwrap().write_all(data).unwrap();
    child.wait_with_output().unwrap()
}

#[test]
fn real_local_workflow_returns_the_worker_result() {
    if Command::new("temporal").arg("--version").output().is_err() {
        return;
    }
    let output = invoke("첫째\r\n둘째\u{2028}🙂".as_bytes(), None);
    assert!(
        output.status.success(),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    let result: Value = serde_json::from_slice(&output.stdout).unwrap();
    assert_eq!(result, json!({"characters":8,"lines":3}));
}

#[test]
fn missing_cli_and_invalid_input_are_observable_errors() {
    for (data, reason) in [(b"".as_slice(), "temporal CLI"), (&[0xff], "utf-8")] {
        let output = invoke(data, Some(""));
        assert!(!output.status.success());
        assert!(output.stdout.is_empty());
        let error: Value = serde_json::from_slice(&output.stderr).unwrap();
        assert!(
            error["error"]
                .as_str()
                .unwrap()
                .to_lowercase()
                .contains(&reason.to_lowercase())
        );
    }
}
