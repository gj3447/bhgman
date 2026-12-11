//! Isolated Temporal workflow round trip for the registered development harness.
use serde::{Deserialize, Serialize};
use std::{
    env,
    error::Error,
    io::{self, IsTerminal, Read},
    os::unix::fs::PermissionsExt,
    time::Duration,
};
use temporalio_client::{Client, WorkflowGetResultOptions, WorkflowStartOptions};
use temporalio_macros::{workflow, workflow_methods};
use temporalio_sdk::{
    Runtime, Worker, WorkerOptions, WorkflowContext, WorkflowResult,
    testing::{
        DevServerLogLevel, EphemeralExe, LocalWorkflowEnvironmentOptions, WorkflowEnvironment,
    },
};

type ToolResult<T> = std::result::Result<T, Box<dyn Error>>;
const QUEUE: &str = "harness-text-metrics";

#[derive(Debug, PartialEq, Serialize, Deserialize)]
pub struct Counts {
    lines: usize,
    characters: usize,
}

fn counts(text: &str) -> Counts {
    let mut lines = 0;
    let mut characters = 0;
    let mut previous_cr = false;
    let mut ends_in_break = false;
    for ch in text.chars() {
        characters += 1;
        ends_in_break = matches!(
            ch,
            '\n' | '\r' | '\u{b}' | '\u{c}' | '\u{1c}'
                ..='\u{1e}' | '\u{85}' | '\u{2028}' | '\u{2029}'
        );
        if ends_in_break && !(previous_cr && ch == '\n') {
            lines += 1;
        }
        previous_cr = ch == '\r';
    }
    Counts {
        lines: lines + usize::from(characters > 0 && !ends_in_break),
        characters,
    }
}

#[workflow]
#[derive(Default)]
pub struct TextMetrics;

#[workflow_methods]
impl TextMetrics {
    #[run]
    pub async fn run(_ctx: &mut WorkflowContext<Self>, text: String) -> WorkflowResult<Counts> {
        Ok(counts(&text))
    }
}

async fn round_trip(client: Client, text: String) -> ToolResult<Counts> {
    let runtime = Runtime::from_current_tokio(Default::default())?;
    let options = WorkerOptions::new(QUEUE)
        .register_workflow::<TextMetrics>()?
        .build();
    let mut worker = Worker::new(&runtime, client.clone(), options)?;
    let stop = worker.shutdown_handle();
    let execute = async {
        let start = WorkflowStartOptions::new(QUEUE, "local-text-job")
            .execution_timeout(Duration::from_secs(20))
            .build();
        let handle = client.start_workflow(TextMetrics::run, text, start).await?;
        Ok::<_, Box<dyn Error>>(
            handle
                .get_result(WorkflowGetResultOptions::default())
                .await?,
        )
    };
    let finish = async {
        let result = tokio::time::timeout(Duration::from_secs(25), execute).await;
        stop();
        result?
    };
    let (serving, result) = tokio::join!(worker.run(), finish);
    serving?;
    result
}

async fn run() -> ToolResult<()> {
    let revision = option_env!("BHGMAN_SPIRIT_BUILD_REVISION").unwrap_or("working-tree");
    if env::var_os("BHGMAN_SPIRIT_EXPECT_REVISION").is_some_and(|value| value != revision) {
        return Err("binary does not match the requested source revision".into());
    }
    let args: Vec<_> = env::args().skip(1).collect();
    if args == ["--version"] {
        println!(
            "bhgman-spirit-temporal {} {revision}",
            env!("CARGO_PKG_VERSION")
        );
        return Ok(());
    }
    if args == ["--help"] {
        println!(
            "bhgman-spirit-temporal workflow-metrics\nRead up to 65536 UTF-8 bytes from stdin; return JSON from a local Temporal worker."
        );
        return Ok(());
    }
    if args != ["workflow-metrics"] {
        return Err("expected workflow-metrics".into());
    }
    if io::stdin().is_terminal() {
        return Err("supply UTF-8 text on stdin".into());
    }
    let mut input = Vec::new();
    io::stdin().take(65537).read_to_end(&mut input)?;
    if input.len() > 65536 {
        return Err("input exceeds 65536 bytes".into());
    }
    let text = String::from_utf8(input)?;
    let cli = env::split_paths(&env::var_os("PATH").unwrap_or_default())
        .map(|dir| dir.join("temporal"))
        .find(|path| {
            path.metadata()
                .is_ok_and(|m| m.is_file() && m.permissions().mode() & 0o111 != 0)
        })
        .ok_or("temporal CLI is required on PATH")?
        .canonicalize()?;
    let options = LocalWorkflowEnvironmentOptions::builder()
        .server_executable(EphemeralExe::ExistingPath(
            cli.to_str().ok_or("invalid CLI path")?.to_owned(),
        ))
        .ui(false)
        .log_level(DevServerLogLevel::Error)
        .extra_args(vec!["--output".into(), "none".into()])
        .startup_timeout(Duration::from_secs(25))
        .build();
    let local = WorkflowEnvironment::start_local(options).await?;
    let result = round_trip(local.client().clone(), text).await;
    let shutdown = local.shutdown().await;
    let output = result?;
    shutdown?;
    println!("{}", serde_json::to_string(&output)?);
    Ok(())
}

#[tokio::main(worker_threads = 2)]
async fn main() {
    if let Err(e) = run().await {
        eprintln!("{}", serde_json::json!({"error":e.to_string()}));
        std::process::exit(1);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn python_splitlines_and_unicode_character_count() {
        for (text, lines, characters) in [
            ("", 0, 0),
            ("\r\n", 1, 2),
            ("한\r\n둘", 2, 4),
            ("a\u{85}b\u{2028}🙂\u{2029}", 3, 6),
            ("\u{1c}\u{1d}\u{1e}\u{1f}", 4, 4),
            ("a\u{b}b\u{c}", 2, 4),
        ] {
            assert_eq!(counts(text), Counts { lines, characters });
        }
    }
}
