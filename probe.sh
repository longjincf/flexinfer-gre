set -eu
{ systemd-detect-virt || true
lscpu | head -16
free -h
lsblk -d -o NAME,MODEL,ROTA,TRAN,SIZE | grep -v loop
findmnt -T . -o TARGET,SOURCE,FSTYPE,OPTIONS
ulimit -l
cmake --version
gcc --version
which strace rocm-smi amd-smi || true
cat /sys/class/drm/card?/device/{product_name,subsystem_device,mem_info_vram_total} || true
ps -eo comm,%cpu --sort=-%cpu | head
df -h .
rocm-smi --showproductname | grep 'Card Series'
lscpu -e=cpu,core
} > env.txt 2>&1
