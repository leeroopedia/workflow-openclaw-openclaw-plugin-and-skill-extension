"""Safe subprocess execution helpers.

Wraps ``subprocess.run`` with timeout, logging, and error handling
for npm and other external commands used during plugin installation.
"""

from __future__ import annotations

import logging
import subprocess
from pathlib import Path
from typing import List, Optional

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT_SECONDS = 120


def run_command(
    args: List[str],
    *,
    cwd: Optional[Path] = None,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    capture: bool = True,
) -> subprocess.CompletedProcess[str]:
    """Run an external command with timeout and logging.

    Args:
        args: Command and arguments.
        cwd: Working directory for the command.
        timeout: Maximum seconds before the command is killed.
        capture: Whether to capture stdout/stderr.

    Returns:
        The completed process result.

    Raises:
        subprocess.TimeoutExpired: If the command exceeds *timeout*.
        subprocess.CalledProcessError: If the command exits non-zero.
    """
    logger.debug("Running command: %s (cwd=%s)", " ".join(args), cwd)
    result = subprocess.run(
        args,
        cwd=cwd,
        capture_output=capture,
        text=True,
        timeout=timeout,
        check=True,
    )
    return result


def run_npm_install(
    directory: Path,
    *,
    omit_dev: bool = True,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> subprocess.CompletedProcess[str]:
    """Run ``npm install`` in the given directory.

    Args:
        directory: Path containing a ``package.json``.
        omit_dev: Pass ``--omit=dev`` to skip devDependencies.
        timeout: Seconds before the command is killed.

    Returns:
        The completed process result.
    """
    cmd = ["npm", "install"]
    if omit_dev:
        cmd.append("--omit=dev")
    logger.info("Installing npm dependencies in %s", directory)
    return run_command(cmd, cwd=directory, timeout=timeout)


def run_npm_pack(
    spec: str,
    *,
    output_dir: Path,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> Path:
    """Download a package tarball via ``npm pack``.

    Args:
        spec: npm package specifier (e.g. ``@openclaw/msteams``).
        output_dir: Directory to save the tarball in.
        timeout: Seconds before the command is killed.

    Returns:
        Path to the downloaded ``.tgz`` file.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    logger.info("Packing npm package: %s", spec)
    result = run_command(
        ["npm", "pack", spec, "--pack-destination", str(output_dir)],
        timeout=timeout,
    )
    # npm pack prints the filename on stdout
    tarball_name = result.stdout.strip().splitlines()[-1]
    return output_dir / tarball_name
