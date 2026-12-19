# RockyScience cloud demo

## GitHub Codespaces

At `rockyscience[home]>`, enter `lab rig` and then `guide` on separate lines.

If the prompt does not appear, choose **Terminal → New Terminal** and run

```sh
python3 -ISB deploy/demo.py
```

Follow the [two-reading example](../README.md#identify-six-resonators-in-two-readings) to check and replay a result. Type `quit` to leave the terminal. Stop the codespace when finished.

### How it starts

Review the [container settings](../.devcontainer/devcontainer.json) and [startup task](../.vscode/tasks.json) before allowing automatic tasks in a trusted workspace.

In Codespaces, the automatic task, the command above and `python3 -m rockyscience tui` use the same [launcher](demo.py). It clears inherited environment variables and reads the package and public inputs from the workspace's current Git commit into a private temporary directory. This preserves the terminal's source checks on shared mounts. Uncommitted edits are excluded. The launcher leaves the checkout and its permissions unchanged.

Both C99 kernels compile locally for the session. The surrounding workspace has an ordinary shell and may have network access. Codespaces and Docker include the built-in tools and archived RockyBench-80 public inputs. Live sandboxed Lean checks are unavailable in these Linux environments.

## Docker

The [Dockerfile](../Dockerfile) uses two Bookworm images. The [build](build.py) compiles the kernels. The [runtime](image.py) checks their source and binary digests. The [build context](../.dockerignore) lists the permitted files.

From the repository root, build the image and start a read-only, non-root terminal with networking disabled.

```sh
docker build -t rockyscience .
docker run --rm -it --network=none --read-only --cap-drop=ALL --security-opt=no-new-privileges rockyscience
```

Use [the lab commands](../LABS.md) inside the terminal. To recompute [Table 2](../benchmarks/README.md), use the source tree. The small runtime image omits the benchmark records and study scripts.
