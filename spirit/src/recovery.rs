//! The fixed after-create fixture. The checkpoint outlives each worker process.
//! A kernel watch measures writes independently of the controller's reply.
use crate::Result;
use rustix::fs::inotify::{self, CreateFlags, ReadFlags, Reader, WatchFlags};
use serde_json::{json, Value};
use std::{
    env,
    fs::{self, File, Permissions},
    io::{self, Read, Write},
    mem::MaybeUninit,
    os::unix::fs::PermissionsExt,
    path::Path,
    process::{self, Command},
};

const PENDING: &[u8] = b"bhgman-spirit/v1 publish result.txt\n";
const PAYLOAD: &[u8] = b"recovery fixture\n";
const INTERRUPTED: i32 = 73;

fn publish(path: &Path) -> Result<&'static str> {
    match File::create_new(path) {
        Ok(mut file) => {
            file.write_all(PAYLOAD)?;
            file.sync_all()?;
            Ok("wrote")
        }
        Err(e) if e.kind() == io::ErrorKind::AlreadyExists => Ok(if fs::read(path)? == PAYLOAD {
            "recovered"
        } else {
            "conflict"
        }),
        Err(e) => Err(e.into()),
    }
}

pub fn worker(interrupt: bool) -> Result<()> {
    // Both workers receive the same private pending operation on an inherited file.
    let mut pending = Vec::new();
    io::stdin()
        .take(PENDING.len() as u64 + 1)
        .read_to_end(&mut pending)?;
    if pending != PENDING || fs::read("pending")? != PENDING {
        return Err("missing or invalid recovery checkpoint".into());
    }
    let outcome = publish(Path::new("result.txt"))?;
    if interrupt {
        process::exit(INTERRUPTED);
    }
    fs::rename("pending", "complete")?;
    println!("{outcome}");
    Ok(())
}

fn writes(reader: &mut Reader<'_, rustix::fd::OwnedFd>) -> Result<u32> {
    let mut total = 0;
    loop {
        match reader.next() {
            Ok(event)
                if event
                    .events()
                    .intersects(ReadFlags::QUEUE_OVERFLOW | ReadFlags::IGNORED) =>
            {
                return Err("lost file observation".into())
            }
            Ok(event)
                if event.events().contains(ReadFlags::CLOSE_WRITE)
                    && event
                        .file_name()
                        .is_some_and(|name| name.to_bytes() == b"result.txt") =>
            {
                total += 1
            }
            Ok(_) => {}
            Err(rustix::io::Errno::INTR) => continue,
            Err(rustix::io::Errno::AGAIN) => return Ok(total),
            Err(e) => return Err(e.into()),
        }
    }
}

pub fn observe() -> Result<Value> {
    let parent = env::var_os("STORAGE_MEMORY_TMPDIR")
        .map(std::path::PathBuf::from)
        .unwrap_or_else(env::temp_dir);
    let job = tempfile::Builder::new()
        .permissions(Permissions::from_mode(0o700))
        .tempdir_in(parent)?;
    let checkpoint = job.path().join("pending");
    let mut file = File::create_new(&checkpoint)?;
    file.write_all(PENDING)?;
    file.sync_all()?;
    drop(file);
    let fd = inotify::init(CreateFlags::NONBLOCK | CreateFlags::CLOEXEC)?;
    inotify::add_watch(&fd, job.path(), WatchFlags::CLOSE_WRITE)?;
    let mut buffer = [MaybeUninit::uninit(); 4096];
    let mut reader = Reader::new(fd, &mut buffer);
    let exe = env::current_exe()?;
    let phase = |arg: &str, expected: i32| -> Result<String> {
        let output = Command::new(&exe)
            .arg(arg)
            .current_dir(job.path())
            .stdin(File::open(&checkpoint)?)
            .output()?;
        if output.status.code() != Some(expected) {
            return Err(format!(
                "worker {}: {}",
                output.status,
                String::from_utf8_lossy(&output.stderr)
            )
            .into());
        }
        Ok(String::from_utf8(output.stdout)?.trim_end().to_owned())
    };
    phase("--after-create", INTERRUPTED)?;
    let first = writes(&mut reader)?;
    let outcome = phase("--resume", 0)?;
    let resumed = writes(&mut reader)?;
    if fs::read(job.path().join("complete"))? != PENDING {
        return Err("missing completed recovery checkpoint".into());
    }
    let content = if fs::read(job.path().join("result.txt"))? == PAYLOAD {
        "expected"
    } else {
        "foreign"
    };
    Ok(
        json!({"case":"after-create", "policy":"inspect-file", "first":first,
              "resumed":resumed, "outcome":outcome, "content":content}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn existing_foreign_bytes_survive_recovery() {
        let tmp = tempfile::tempdir().unwrap();
        let file = tmp.path().join("result.txt");
        fs::write(&file, b"foreign").unwrap();
        assert_eq!(publish(&file).unwrap(), "conflict");
        assert_eq!(fs::read(file).unwrap(), b"foreign");
    }
}
