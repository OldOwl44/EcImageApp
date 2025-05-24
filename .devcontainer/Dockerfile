FROM mambaorg/micromamba:1.5.6

USER root

ARG USERNAME=vscode
ARG USER_ID=1000
ARG GROUP_ID=$USER_ID
RUN apt-get update \
    && apt-get upgrade -y \
    && apt-get install -y \
    sudo \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid $GROUP_ID $USERNAME \
    && useradd -m -s /bin/bash -u $USER_ID -g $GROUP_ID -G sudo $USERNAME \
    && echo $USERNAME ALL=\(root\) NOPASSWD:ALL > /etc/sudoers.d/$USERNAME \
    && chmod 0440 /etc/sudoers.d/$USERNAME

USER vscode

WORKDIR /app

COPY .config/executionEnv.yml /tmp/executionEnv.yml

RUN micromamba create -y -f /tmp/executionEnv.yml -n ec-image-sort-env

ENV MAMBA_DEFAULT_ENV=ec-image-sort-env
ENV PATH=/opt/conda/envs/ec-image-sort-env/bin:$PATH

CMD ["bash"]