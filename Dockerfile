# Build once using the same Bookworm C toolchain as the development container.
FROM mcr.microsoft.com/devcontainers/python:1-3.12-bookworm AS build
WORKDIR /opt/rockyscience
COPY rockyscience/ rockyscience/
COPY deploy/build.py deploy/build.py
RUN python3 -ISB deploy/build.py

FROM python:3.12-slim-bookworm
WORKDIR /opt/rockyscience
COPY LICENSE LICENSE
COPY proofs/LICENSE proofs/LICENSE
COPY notices/Lean-4.32/LICENSE notices/Lean-4.32/LICENSE
COPY SOURCES.md WEB-SOURCES.md ./
COPY --from=build /opt/rockyscience/bin/ bin/
COPY --from=build /opt/rockyscience/rockyscience/ rockyscience/
COPY benchmarks/rockybench80_public/ benchmarks/rockybench80_public/
COPY deploy/demo.py deploy/image.py deploy/
USER 65534:65534
ENTRYPOINT ["python3", "-ISB", "deploy/image.py"]
