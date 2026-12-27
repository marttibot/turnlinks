# TurnLinks in a container, for the CPU:
#   docker build -t turnlinks .
#   docker run --rm -v "$PWD/out:/work/out" turnlinks run configs/PHerc1447.json out/slab --z0 6192 --z1 6336
# Any other program:  docker run --rm --entrypoint python3 -v "$PWD/out:/work/out" turnlinks src/flatten.py out/slab/surfaces out/flat --strips
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends g++ make libglib2.0-0 && rm -rf /var/lib/apt/lists/*
WORKDIR /work
COPY requirements.txt .
# PyTorch is only needed by src/read_ink.py
RUN pip install --no-cache-dir -r requirements.txt && pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
COPY . .
# the programs run on every x86-64 processor with AVX2; use the default flags of the Makefile for your own computer
RUN make CXXFLAGS="-O3 $(test $(uname -m) = x86_64 && echo -march=x86-64-v3) -ffast-math -std=gnu++17"
ENTRYPOINT ["python3", "turnlinks.py"]
