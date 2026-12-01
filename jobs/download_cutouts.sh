#!/bin/bash
#SBATCH --job-name=download_cutouts
#SBATCH --partition=normal
#SBATCH --account=vivaorg_18040237
#SBATCH --cpus-per-task=4
#SBATCH --mem=10G
#SBATCH --time=03:00:00
#SBATCH --output=%x_%j.out
#SBATCH --error=%x_%j.err

# Europe cutouts of the candidate weather years of #17 (about 6.6 GB each)
# into the folder `retrieve_cutout` writes to. Each file is checked against
# the server: size and the multipart ETag (MD5 over the MD5s of 512 MiB
# parts). Only a verified file is moved into place; a complete .part file
# from an earlier attempt is checked again without a new download.
# Memory: nine checks with one 512 MiB part each.
URL=https://data.pypsa.org/workflows/cutout/v1.0
DIR=/workdir/bt713593/hydro-pumping-value/pypsa-eur/data/cutout/archive/v1.0
YEARS="2008 2009 2010 2012 2019 2020 2021 2022 2023"

fetch() {
    local y=$1 f=europe-$1-sarah3-era5.nc
    if [ -f "$DIR/$f" ]; then echo "$f exists, skipped"; return; fi
    local head size etag
    head=$(curl -sfI "$URL/$f") || { echo "$f: HEAD failed"; return 1; }
    size=$(echo "$head" | grep -i '^content-length' | tr -dc '0-9')
    etag=$(echo "$head" | grep -i '^etag' | cut -d'"' -f2)
    if [ "$(stat -c %s "$DIR/$f.part" 2>/dev/null)" != "$size" ]; then
        rm -f "$DIR/$f.part"
        curl -sf --retry 3 -o "$DIR/$f.part" "$URL/$f" || { echo "$f: download failed"; return 1; }
    fi
    python3 - "$DIR/$f.part" "$size" "$etag" <<'EOF' || { echo "$f: check failed"; return 1; }
import hashlib, os, sys
fn, size, etag = sys.argv[1], int(sys.argv[2]), sys.argv[3]
assert os.path.getsize(fn) == size, f"size {os.path.getsize(fn)} != {size}"
part = 512 * 1024**2
digests = []
with open(fn, "rb") as fh:
    while chunk := fh.read(part):
        digests.append(hashlib.md5(chunk).digest())
local = f"{hashlib.md5(b''.join(digests)).hexdigest()}-{len(digests)}"
assert local == etag, f"etag {local} != {etag}"
print(f"{os.path.basename(fn)}: size {size} and etag {etag} match")
EOF
    mv "$DIR/$f.part" "$DIR/$f"
}

for y in $YEARS; do fetch $y & done
wait
ls -l $DIR
