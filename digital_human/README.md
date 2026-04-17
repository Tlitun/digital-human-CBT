# Meta

基于 ER-NeRF 的流式数字人推理服务，本文档只说明两件事：

1. 如何启动数字人生成。
2. 如何通过 RTMP 或 WebRTC 输出音视频流。

项目主入口是 `app.py`。启动后会同时暴露两类服务：

- `8000`：Flask HTTP 控制接口
- `8010`：静态文件 + WebRTC `offer` 接口

## 1. 运行前准备

### 1.1 环境

README 原始环境为 Ubuntu 20.04、Python 3.10、PyTorch 1.12、CUDA 11.3。

最小安装步骤：

```bash
conda create -n nerfstream python=3.10
conda activate nerfstream
conda install pytorch==1.12.1 torchvision==0.13.1 cudatoolkit=11.3 -c pytorch
pip install -r requirements.txt
pip install "git+https://github.com/facebookresearch/pytorch3d.git"
pip install tensorflow-gpu==2.8.0
```

如果你要走当前仓库里的 RTMP 路径，还需要安装 `python_rtmpstream`：

```bash
pip install "git+https://github.com/lipku/python_rtmpstream.git"
```

如果你的环境无法直接访问 Hugging Face，可以在启动前设置：

```bash
export HF_ENDPOINT=https://hf-mirror.com
```

### 1.2 数字人模型文件

`app.py` 默认写的是 Linux 绝对路径，实际使用时建议始终显式传入下面三个参数：

- `--pose`：位姿文件
- `--au`：眼部 AU / 眨眼数据
- `--ckpt`：ER-NeRF 权重

推荐目录结构：

```text
data/
├── data_kf.json
├── au.csv
└── pretrained/
    └── ngp_kf.pth
```

## 2. 启动数字人生成

最小启动命令：

```bash
python app.py \
  --pose data/data_kf.json \
  --au data/au.csv \
  --ckpt data/pretrained/ngp_kf.pth
```

常用可选参数：

- `--W 440 --H 440`：输出画面尺寸
- `--bg_img bg.jpg`：背景图
- `--asr_model facebook/hubert-large-ls960-ft`：如果你的模型训练时使用的是 Hubert 特征
- `--transport rtmp|webrtc`：选择输出方式，默认 `rtmp`
- `--push_url rtmp://localhost/live/livestream`：RTMP 推流地址
- `--TTS_SERVER_IP 127.0.0.1 --TTS_SERVER_PORT 5623`：文本播报服务的 IP 和端口

说明：

- `app.py` 启动后会直接进入实时推理模式，不走训练流程。
- 文本转语音会请求 `http://<TTS_SERVER_IP>:<TTS_SERVER_PORT>/clone`。如果你没有这个服务，需要自行替换 `app.py` 中的 `txt_to_audio/main` 逻辑，或接入你自己的 TTS 服务，否则只能验证渲染与推流链路，无法直接用文本驱动播报。

## 3. RTMP 输出

### 3.1 启动 SRS

先启动一个 RTMP 服务器。最简单的方式是跑 SRS：

```bash
docker run --rm -it \
  -p 1935:1935 \
  -p 1985:1985 \
  -p 8080:8080 \
  registry.cn-hangzhou.aliyuncs.com/ossrs/srs:5
```

### 3.2 启动数字人

```bash
python app.py \
  --pose data/data_kf.json \
  --au data/au.csv \
  --ckpt data/pretrained/ngp_kf.pth \
  --transport rtmp \
  --push_url rtmp://localhost/live/livestream
```

### 3.3 查看流

启动成功后，可以通过下面两种方式看流：

- RTMP：`rtmp://<server-ip>/live/livestream`
- HTTP-FLV：`http://<server-ip>:8080/live/livestream.flv`

仓库中自带的相关页面：

- `http://<server-ip>:8010/echo.html`：文本输入 + RTMP 预览页

说明：

- `echo.html` 会向 `http://<server-ip>:8000/humanecho` 发送 HTTP POST 请求。
- 该页面依赖服务端可用的 TTS 逻辑。

## 4. WebRTC 输出

### 4.1 启动数字人

```bash
python app.py \
  --pose data/data_kf.json \
  --au data/au.csv \
  --ckpt data/pretrained/ngp_kf.pth \
  --transport webrtc
```

### 4.2 信令接口

WebRTC 模式下，服务端会在 `8010` 暴露：

- `POST /offer`

请求体格式：

```json
{
  "sdp": "<browser offer sdp>",
  "type": "offer"
}
```

返回值格式：

```json
{
  "sdp": "<server answer sdp>",
  "type": "answer"
}
```

### 4.3 浏览器接入示例

浏览器端可以直接打开：

- `http://<server-ip>:8010/webrtc.html`

该页面会通过同源 `POST /offer` 发起 WebRTC 协商，接通后音频和视频都会直接回传到浏览器。

## 5. 两种输出方式的区别

- RTMP：更适合接入 SRS、OBS、CDN、直播播放器，链路清晰，便于二次分发。
- WebRTC：更适合超低延迟预览、浏览器直连和交互场景。

## 6. 排错建议

- 启动时报找不到模型文件：优先检查 `--pose`、`--au`、`--ckpt` 是否传了你本机的真实路径。
- RTMP 没有画面：先确认 SRS 是否已启动，再检查 `--push_url` 是否和 SRS 地址一致。
- WebRTC 连接不上：确认客户端是否把 `offer` 正确发到了 `http://<server-ip>:8010/offer`。
- 文本输入页面无法驱动说话：检查 `app.py` 里的 TTS 服务地址是否可用。
