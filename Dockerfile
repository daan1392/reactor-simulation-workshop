FROM mcr.microsoft.com/devcontainers/base:bookworm

# Install minimal system dependencies
RUN apt-get --allow-releaseinfo-change update && \
    apt-get --yes install \
    python3-pip \
    python3-venv \
    git \
    cmake \
    gfortran \
    g++ \
    libhdf5-dev \
    mpich \
    wget 

# Set up Python environment
ENV VIRTUAL_ENV=/opt/venv
RUN python3 -m venv $VIRTUAL_ENV
ENV PATH="$VIRTUAL_ENV/bin:$PATH"

ARG NB_USER=ulb
ARG NB_UID=1000
ENV USER=${NB_USER}
ENV NB_UID=${NB_UID}
ENV HOME=/home/${NB_USER}


# Install Python packages
RUN pip install --upgrade pip && \
    pip install \
    numpy \
    scipy \
    matplotlib \
    pandas \
    jupyterlab

# Install OpenMC from source
RUN git clone --single-branch --branch develop --depth 1 https://github.com/openmc-dev/openmc.git && \
    cd openmc && \
    git fetch --tags && \
    git checkout v0.15.3 && \
    mkdir build && \
    cd build && \
    cmake .. && \
    make && \
    make install && \
    cd /openmc/ && \
    pip install .

RUN pip install \
    openmc_data_downloader \
    openmc_depletion_plotter \
    openmc_data

# Download nuclear data
# A trimmed ENDF/B-VIII.0 library, see nuclear-data/README.md. It is stored outside
# ${HOME}, so that Docker does not copy it into the volume with the notebooks.
ARG NUCLEAR_DATA_URL=https://github.com/daan1392/reactor-simulation-workshop/releases/download/nuclear-data-v1/workshop-endfb-viii.0.tar.xz
ARG NUCLEAR_DATA_SHA256=e169173204f792661512d9560d0e4908b91a333e350c1cdd9aed43a62837f71f
RUN mkdir -p /opt/nuclear-data && \
    for part in 1 2; do wget -q -O - ${NUCLEAR_DATA_URL}.part${part} || exit 1; done > /tmp/nuclear-data.tar.xz && \
    echo "${NUCLEAR_DATA_SHA256}  /tmp/nuclear-data.tar.xz" | sha256sum -c - && \
    tar -xf /tmp/nuclear-data.tar.xz -C /opt/nuclear-data && \
    rm /tmp/nuclear-data.tar.xz

ENV OPENMC_CROSS_SECTIONS=/opt/nuclear-data/cross_sections.xml

# Copy workshop files
COPY Datalabs/ ${HOME}/Datalabs/
COPY Extra/ ${HOME}/Extra/
COPY data/ ${HOME}/data/ 

WORKDIR ${HOME}

ENV PORT=8888

CMD ["jupyter", "lab", "--notebook-dir=/home/ulb/", "--port=8888", "--no-browser", "--ip=0.0.0.0", "--allow-root"]
