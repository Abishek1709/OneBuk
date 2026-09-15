"""
OneBuk / IAECLS — Remote Raspberry Pi 4 Execution & Deployment Utility
"""

import os
import sys
import time
import socket
from pathlib import Path
import paramiko

PI_HOST = "192.168.29.90"
PI_USER = "onebuk"
PI_PASS = "Founders$54321"
KEY_PATH = Path(os.environ.get("USERPROFILE", "")) / ".ssh" / "id_ed25519"


def get_client() -> paramiko.SSHClient:
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    
    # Try key first if available, else password
    if KEY_PATH.exists():
        try:
            client.connect(PI_HOST, username=PI_USER, key_filename=str(KEY_PATH), timeout=10)
            return client
        except Exception:
            pass
    
    client.connect(PI_HOST, username=PI_USER, password=PI_PASS, timeout=10)
    return client


def setup_ssh_key():
    """Appends local public key to remote authorized_keys for key-based auth."""
    pub_path = KEY_PATH.with_suffix(".pub")
    if not pub_path.exists():
        print("No local public key found.")
        return
    with open(pub_path, "r", encoding="utf-8") as f:
        pub_key = f.read().strip()
    
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(PI_HOST, username=PI_USER, password=PI_PASS, timeout=10)
    cmd = f'mkdir -p ~/.ssh && chmod 700 ~/.ssh && echo "{pub_key}" >> ~/.ssh/authorized_keys && sort -u ~/.ssh/authorized_keys -o ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys'
    _, stdout, stderr = client.exec_command(cmd)
    stdout.channel.recv_exit_status()
    print("SSH public key successfully installed on Raspberry Pi.")
    client.close()


def run_command(cmd: str, timeout: int = 300, print_output: bool = True) -> int:
    client = get_client()
    try:
        print(f"\n[PI4: {PI_USER}@{PI_HOST}]$ {cmd}")
        stdin, stdout, stderr = client.exec_command(cmd, timeout=timeout)
        
        output_lines = []
        for line in stdout:
            if print_output:
                print(line, end="")
            output_lines.append(line)
            
        err_lines = []
        for line in stderr:
            if print_output:
                print(f"[ERR] {line}", end="")
            err_lines.append(line)
            
        exit_status = stdout.channel.recv_exit_status()
        return exit_status
    finally:
        client.close()


def upload_directory(local_dir: Path, remote_dir: str):
    """Recursively uploads a directory via SFTP, skipping ignored folders."""
    client = get_client()
    sftp = client.open_sftp()
    
    # Ensure remote base dir
    def mkdir_p(remote_path):
        parts = remote_path.replace("\\", "/").split("/")
        cur = ""
        for p in parts:
            if not p:
                cur = "/"
                continue
            cur = f"{cur}/{p}" if cur != "/" else f"/{p}"
            try:
                sftp.stat(cur)
            except IOError:
                try:
                    sftp.mkdir(cur)
                except IOError:
                    pass

    mkdir_p(remote_dir)

    ignore_patterns = {".git", "node_modules", "ai_env", "__pycache__", ".venv", "venv", ".idea", ".vscode"}

    count = 0
    total_bytes = 0
    t0 = time.time()
    for root, dirs, files in os.walk(local_dir):
        # Exclude ignored directories in-place
        dirs[:] = [d for d in dirs if d not in ignore_patterns]
        rel_path = Path(root).relative_to(local_dir)
        target_remote = f"{remote_dir}/{rel_path.as_posix()}" if rel_path != Path(".") else remote_dir
        mkdir_p(target_remote)

        for f in files:
            if f.endswith(".pyc"):
                continue
            local_file = Path(root) / f
            remote_file = f"{target_remote}/{f}".replace("\\", "/")
            try:
                sftp.put(str(local_file), remote_file)
                count += 1
                total_bytes += local_file.stat().st_size
                if count % 50 == 0:
                    print(f"Uploaded {count} files ({total_bytes / (1024*1024):.1f} MB)...")
            except Exception as e:
                print(f"Failed to upload {local_file}: {e}")

    dt = time.time() - t0
    print(f"Successfully uploaded {count} files ({total_bytes / (1024*1024):.2f} MB) in {dt:.1f}s.")
    sftp.close()
    client.close()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "setup_key":
        setup_ssh_key()
    elif len(sys.argv) > 1 and sys.argv[1] == "sync":
        upload_directory(Path(__file__).resolve().parent.parent, "/home/onebuk/OneBuk")
    elif len(sys.argv) > 1:
        cmd = " ".join(sys.argv[1:])
        sys.exit(run_command(cmd))
    else:
        # Default test
        setup_ssh_key()
        run_command("uname -a && cat /etc/os-release | grep PRETTY_NAME && python3 --version && git --version")
