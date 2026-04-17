
# install depend

FROM ubuntu:20.04
ENV DEBIAN_FRONTEND=noninteractive
# 设置代理源以加快apt-get速度（可选）
COPY sources.list /etc/apt/sources.list
RUN mkdir -p /etc/apt/apt.conf.d/
RUN echo 'Acquire::https::Verify-Peer "false";' > /etc/apt/apt.conf.d/99verify-peer.conf
RUN echo 'Acquire::https::Verify-Host "false";' >> /etc/apt/apt.conf.d/99verify-peer.conf

ENV TZ=Asia/Shanghai

RUN apt-get update -yq --fix-missing \
    && apt-get install -yq --no-install-recommends \
        pkg-config \
        wget \
        cmake \
        curl \
        git \
        vim \
        openssh-server \
        bzip2 \
    && mkdir /var/run/sshd \
    && mkdir /data


# 设置root用户的SSH登录权限
RUN sed -i 's/#PermitRootLogin prohibit-password/PermitRootLogin yes/' /etc/ssh/sshd_config
RUN echo 'root:password' | chpasswd

## 安装Conda
#RUN wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
#RUN sh Miniconda3-latest-Linux-x86_64.sh -b -u -p ~/miniconda3
#RUN ~/miniconda3/bin/conda init
#RUN source ~/.bashrc

# 复制Python项目和环境文件
COPY . /data/meta2

#RUN conda create -n nerfstream python=3.10
#RUN conda activate nerfstream
#
#RUN pip config set global.index-url https://mirrors.aliyun.com/pypi/simple/
# 暴露SSH端口
EXPOSE 22

# 启动SSH服务
CMD ["/usr/sbin/sshd", "-D"]