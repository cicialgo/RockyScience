# Optional terminal environments

The [local workbench](../README.md) works directly from the source tree. These alternatives require container images. Both launch the public terminal with the built-in tools and archived RockyBench-80 public inputs. Live sandboxed Lean checks are unavailable in these Linux environments.

## GitHub Codespaces

In a GitHub checkout with Codespaces available, create a codespace through **Code → Codespaces**. Review the [container settings](../.devcontainer/devcontainer.json) and [startup task](../.vscode/tasks.json) before allowing automatic tasks in a trusted workspace.

If the terminal does not open automatically, run this in the workspace shell.

```sh
python3 -ISB deploy/demo.py
```

The [launcher](demo.py) clears inherited environment variables and compiles both bundled C99 kernels in temporary directories for the session. The surrounding workspace has an ordinary shell and may have network access. Enter `lab rig` followed by `guide`. Use `quit` to leave the terminal and stop the codespace when finished.

## Docker

The [Dockerfile](../Dockerfile) uses two Bookworm images. The [build](build.py) compiles the kernels. The [runtime](image.py) checks their source and binary digests. The [build context](../.dockerignore) lists the permitted files.

From the repository root, build the image and start a read-only, non-root terminal with networking disabled.

```sh
docker build -t rockyscience .
docker run --rm -it --network=none --read-only --cap-drop=ALL --security-opt=no-new-privileges rockyscience
```

Use [the lab commands](../LABS.md) inside the terminal. To recompute [Table 2](../benchmarks/README.md), use the source tree. The small runtime image omits the benchmark records and study scripts.
