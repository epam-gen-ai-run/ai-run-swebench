ARCH=$(uname -m)

# Set the appropriate architecture for the Miniconda download
if [ "$ARCH" = "aarch64" ] || [ "$ARCH" = "arm64" ]; then
    MINICONDA_ARCH="aarch64"
else
    MINICONDA_ARCH="x86_64"
fi

mkdir -p ~/miniconda3
wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-${MINICONDA_ARCH}.sh -O ~/miniconda3/miniconda.sh
bash ~/miniconda3/miniconda.sh -b -u -p ~/miniconda3
rm ~/miniconda3/miniconda.sh