# syntax=docker/dockerfile:1
# check=skip=FromPlatformFlagConstDisallowed
#
# The RSL* toolchain from the thesis "Model Checking Support for the RSL*
# Specification Language" (DTU, 2026), its model checkers, and mCRL2.
#
#   rslst       RSL* type checker + unfolder
#   Transpiler  RSL* -> nuXmv / NuSMV / RT-Tester translator + model-check driver
#   nuXmv       model checker   (academic/non-commercial licence, NOT redistributable)
#   NuSMV       model checker   (LGPL)
#   mCRL2       toolset         (target language of the special course)
#
# Build:  docker build -t rslstar .
# Use:    docker run --rm -it --platform linux/amd64 -v "$PWD":/work rslstar
#
# See README.md for details.

# Pinned versions. Override with --build-arg NAME=value.
ARG RSLSTAR_REPO=https://github.com/Edvold/rslstar-model-checker.git
ARG RSLSTAR_COMMIT=c3c5e37c5be868dba4f3de6694b06743422d7df7
ARG NUXMV_VERSION=2.2.0
ARG NUXMV_SHA256=d31709895ae2d7737e1e3c59eec9442c76527d2273380eaff6f3aea8cce9f946
ARG NUSMV_VERSION=2.7.1
ARG NUSMV_SHA256=894dc71f0997683f28d4dc3512e3a6b608e02b9700e5e813017931df2d11883c
ARG MCRL2_VERSION=202607.0
ARG MCRL2_SHA256=00cb4c347638b3a418fb67c9d67b8d2bf2245e10d4affa4cd993b1c357bde969

# ---------------------------------------------------------------------------
# Stage 1: build rslst and Transpiler (F#, .NET 9).
# Runs natively on the build machine (e.g. an arm64 Mac) and cross-compiles to
# self-contained linux-x64 executables, so the .NET SDK never runs emulated.
# ---------------------------------------------------------------------------
FROM --platform=$BUILDPLATFORM mcr.microsoft.com/dotnet/sdk:9.0 AS build
ARG RSLSTAR_REPO
ARG RSLSTAR_COMMIT
ARG APPLY_PATCHES=1
ENV DOTNET_CLI_TELEMETRY_OPTOUT=1 \
    DOTNET_NOLOGO=1
WORKDIR /src
RUN git init -q . \
 && git remote add origin "$RSLSTAR_REPO" \
 && git fetch -q --depth 1 origin "$RSLSTAR_COMMIT" \
 && git checkout -q FETCH_HEAD
# Small fixes to upstream (see patches/ and README.md, "Changes to upstream"):
#  0001  error messages crashed without a TTY and were printed as UTF-16
#  0002  --check-file was ignored/misresolved, giving false "successful" results;
#        NuSMV now defaults to check_file_nusmv.txt
# Build with --build-arg APPLY_PATCHES=0 to get the unmodified upstream code.
COPY patches/ /patches/
RUN if [ "$APPLY_PATCHES" = 1 ]; then git apply -v /patches/*.patch; fi
RUN for proj in rslstar-transpiler/src/RSLStarTranspiler.fsproj \
                src/Transpiler/Transpiler.fsproj; do \
      dotnet publish "$proj" -c Release -r linux-x64 --self-contained true \
        -p:PublishSingleFile=true -p:DebugType=none -o /out/bin || exit 1; \
    done
# Example specs from the thesis benchmarks (generic sources only; the
# *_unfolded.rsl files can be regenerated with `rslst unfold`).
RUN mkdir -p /out/examples \
 && cd benchmark \
 && find . -path '*/rslst_*' -name '*.rsl' ! -name '*_unfolded.rsl' \
      -exec cp --parents {} /out/examples/ \; \
 && cp -r /src/tests/cases /out/examples/translator-test-cases

# ---------------------------------------------------------------------------
# Stage 2: download and verify the model checkers and mCRL2.
# ---------------------------------------------------------------------------
FROM --platform=$BUILDPLATFORM ubuntu:24.04 AS fetch
ARG NUXMV_VERSION
ARG NUXMV_SHA256
ARG NUSMV_VERSION
ARG NUSMV_SHA256
ARG MCRL2_VERSION
ARG MCRL2_SHA256
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl xz-utils \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /dl
# nuXmv: ships its own libs under usr/local/lib and a launcher (bin/nuXmv.sh)
# that puts them on LD_LIBRARY_PATH. It also bundles libc.so.6/libm.so.6 from
# Ubuntu 22.04; those are removed so the (newer, compatible) system glibc is used.
RUN curl -fsSLo nuxmv.tar.xz \
      "https://nuxmv.fbk.eu/downloads/${NUXMV_VERSION}/nuXmv-${NUXMV_VERSION}-linux64.tar.xz" \
 && echo "${NUXMV_SHA256}  nuxmv.tar.xz" | sha256sum -c - \
 && tar -xJf nuxmv.tar.xz \
 && mv "nuXmv-${NUXMV_VERSION}-linux64/usr/local" /opt/nuxmv \
 && cp "nuXmv-${NUXMV_VERSION}-linux64/LICENSE.txt" "nuXmv-${NUXMV_VERSION}-linux64/README.md" /opt/nuxmv/ \
 && rm -f /opt/nuxmv/lib/x86_64-linux-gnu/libc.so.6 /opt/nuxmv/lib/x86_64-linux-gnu/libm.so.6
# NuSMV: prebuilt binary (this URL scheme is valid for 2.7.x).
RUN curl -fsSLo nusmv.tar.xz \
      "https://nusmv.fbk.eu/distrib/${NUSMV_VERSION}/NuSMV-${NUSMV_VERSION}-linux64.tar.xz" \
 && echo "${NUSMV_SHA256}  nusmv.tar.xz" | sha256sum -c - \
 && mkdir -p /opt/nusmv \
 && tar -xJf nusmv.tar.xz -C /opt/nusmv --strip-components=1
# mCRL2: official .deb (built for Ubuntu 24.04, x86-64).
RUN curl -fsSLo mcrl2.deb \
      "https://github.com/mCRL2org/mCRL2/releases/download/mcrl2-${MCRL2_VERSION}/mcrl2-${MCRL2_VERSION}_x86_64.deb" \
 && echo "${MCRL2_SHA256}  mcrl2.deb" | sha256sum -c -

# ---------------------------------------------------------------------------
# Stage 3: runtime image.
# linux/amd64 because nuXmv and the mCRL2 .deb exist only for x86-64. On an
# Apple Silicon Mac this runs under Rosetta via Docker Desktop.
# ---------------------------------------------------------------------------
FROM --platform=linux/amd64 ubuntu:24.04
ARG RSLSTAR_COMMIT
ARG NUXMV_VERSION
ARG NUSMV_VERSION
ARG MCRL2_VERSION
LABEL org.opencontainers.image.title="rslstar" \
      org.opencontainers.image.description="RSL* toolchain (rslst + Transpiler) with nuXmv, NuSMV and mCRL2" \
      org.opencontainers.image.version="${RSLSTAR_COMMIT}" \
      rslstar.commit="${RSLSTAR_COMMIT}" \
      nuxmv.version="${NUXMV_VERSION}" \
      nusmv.version="${NUSMV_VERSION}" \
      mcrl2.version="${MCRL2_VERSION}"
ENV DEBIAN_FRONTEND=noninteractive
# mcrl2 pulls in g++ (needed by its compiling rewriter, -rjittyc) and Qt6 for the GUI tools.
# libicu74 is needed by the self-contained .NET executables; time is used by benchmark scripts.
RUN --mount=type=bind,from=fetch,source=/dl/mcrl2.deb,target=/tmp/mcrl2.deb \
    apt-get update \
 && apt-get install -y --no-install-recommends /tmp/mcrl2.deb libicu74 libedit2 time less \
 && rm -rf /var/lib/apt/lists/*

COPY --from=fetch /opt/nuxmv /opt/nuxmv
COPY --from=fetch /opt/nusmv /opt/nusmv
COPY --from=build /out/bin /opt/rslstar/bin
COPY --from=build /out/examples /opt/rslstar/examples

# Transpiler looks up the executables `nuXmv`, `NuSMV` and `rtt-rsl` on PATH.
# - nuXmv must be started through its launcher (sets LD_LIBRARY_PATH); a symlink
#   would break the launcher's path logic, hence a wrapper script.
# - The NuSMV binary is linked against `libedit.so.0` (Fedora's soname for
#   NetBSD editline); Ubuntu ships the same library as `libedit.so.2`. A private
#   compat symlink, used only by the NuSMV wrapper, bridges the two.
RUN printf '#!/bin/sh\nexec /opt/nuxmv/bin/nuXmv.sh "$@"\n' > /usr/local/bin/nuXmv \
 && mkdir -p /opt/nusmv/compat \
 && ln -s /usr/lib/x86_64-linux-gnu/libedit.so.2 /opt/nusmv/compat/libedit.so.0 \
 && for t in NuSMV ltl2smv; do \
      printf '#!/bin/sh\nLD_LIBRARY_PATH=/opt/nusmv/compat${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH} exec /opt/nusmv/bin/%s "$@"\n' "$t" > /usr/local/bin/$t; \
    done \
 && chmod +x /usr/local/bin/nuXmv /usr/local/bin/NuSMV /usr/local/bin/ltl2smv

# rslst and Transpiler stay in their own directory: Transpiler reads its
# check_file*.txt from the directory of its executable.
ENV PATH=/opt/rslstar/bin:$PATH
WORKDIR /work
CMD ["bash"]
