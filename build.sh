set -euo pipefail
test ! -e src
git clone "${1:-https://github.com/MarmotTech/FlexInfer.git}" src
cd src
git checkout --detach 20084147b094aaf4f948303162934c862fcfc605
test -z "$(git status --porcelain)"
git rev-parse HEAD > ../commit.txt
BUILD_JOBS=8 bash build-host.sh > ../build.log 2>&1
grep -E '^(CMAKE_BUILD_TYPE|GGML_.*:BOOL)' build-host/CMakeCache.txt > ../flags.txt
export LD_LIBRARY_PATH=$PWD/host/lib
for i in {llama,flexinfer}-{bench,cli}; do
 host/bin/$i --help > ../$i.help 2>&1
 ldd host/bin/$i >> ../ldd.txt
done
