# AI 心理咨询数字人系统

这是一个围绕“数字人 + 智能体 + 语音交互”构建的开源项目说明文档。项目目标是将心理咨询场景中的多模块能力串联起来，形成一套可运行、可扩展的数字人交互系统。

整个系统由三个同级项目组成：

- `fronted`：前端客户端，负责用户交互、页面展示、语音输入与数字人播放
- `CBT`：智能体后端，负责对话编排、CBT 咨询逻辑和多智能体协作
- `digital_human`：数字人生成与流媒体传输服务，负责驱动数字人口型/视频并输出实时音视频流

此外，项目还接入了两类关键语音能力：

- 语音识别（ASR）：[SenseVoice](https://github.com/FunAudioLLM/SenseVoice)
- 语音合成（TTS）：[GPT-SoVITS](https://github.com/RVC-Boss/GPT-SoVITS)

## 1. 项目定位

本项目面向“AI 心理陪伴 / 心理咨询数字人”场景，尝试将以下能力组合到一起：

- 多轮对话与智能体协作
- 语音输入与语音输出
- 数字人口播与实时视频展示
- 移动端或多端交互界面

如果你正在做数字人、具身智能体、心理陪伴、AI 导诊或语音助手方向的项目，这套工程结构可以作为一个可落地的参考。

## 2. 目录结构

以下目录为同级目录：

```text
.
├─ fronted/          # UniApp 前端项目
├─ CBT/              # CBT 智能体后端
├─ digital_human/    # 数字人生成与流媒体传输
└─ docx/             # 文档目录
```

## 3. 系统架构

典型调用链路如下：

```text
用户
  -> fronted
  -> 语音识别（SenseVoice）
  -> CBT 智能体后端
  -> 语音合成（GPT-SoVITS）
  -> digital_human
  -> WebRTC / RTMP 音视频流
  -> fronted 展示数字人结果
```

你也可以根据自己的系统设计调整链路，例如：

- 让前端直接对接 ASR / TTS 服务
- 让 CBT 后端统一编排 ASR、LLM、TTS 和数字人服务
- 将 `digital_human` 作为纯渲染与推流服务，由其他模块负责文本与语音调度

## 4. 各模块说明

### 4.1 `fronted`

`fronted` 是项目前端代码，当前是一个基于 UniApp + Vue 2 的移动端项目，适合运行在 App、小程序等场景。

前端主要负责：

- 用户进入数字人页面
- 文本/语音交互
- 展示对话内容
- 拉取或播放数字人音视频流
- 切换不同 AI 人设配置

当前前端仓库里的几个关键点：

- 使用 `HBuilderX` 进行开发与构建
- 入口页面位于 `pages/index/index.vue`
- 数字人页面位于 `pages/ai-video/ai-video.vue`
- 人设配置位于 `config/ai_person_config*.js`
- 当前 `App.vue` 中通过 `uni.$aiPersonConfig` 挂载 AI 人设配置
- `config/open_source_service_config.js` 用于统一管理开放源码版本下的服务地址和密钥占位

前端还保留了 Coze 相关接入与测试代码，因此它既可以作为当前系统的交互层，也可以作为后续自定义后端的展示壳。

### 4.2 `CBT`

`CBT` 是智能体代码，负责心理咨询场景中的对话编排、意图理解、CBT 工作流推进和多智能体协作。

从当前项目结构看，`CBT` 是一个 Python 后端项目，主要特点包括：

- 基于 FastAPI 提供服务
- 实现 CBT 多智能体咨询流程
- 可承接用户文本输入并返回结构化回复
- 可以作为前端与数字人中间的核心“大脑”

建议将 `CBT` 理解为：

- 业务逻辑中心
- 多轮会话状态管理中心
- LLM / Prompt / 角色策略编排中心

### 4.3 `digital_human`

`digital_human` 是数字人生成和流媒体传输代码，负责将文本或语音结果转化为可播放的数字人表现形式，并向外输出实时流。

根据当前目录内容和说明，`digital_human` 主要承担：

- 数字人推理与驱动
- 音视频流生成
- WebRTC / RTMP 推流
- 对外暴露控制接口与播放器访问入口

它可以作为系统中的“数字人渲染层”，将智能体输出真正转化为用户可见、可听的数字人结果。

## 5. 外部能力依赖

### 5.1 语音识别

项目使用 [SenseVoice](https://github.com/FunAudioLLM/SenseVoice) 作为语音识别能力来源。

你可以将 SenseVoice 部署为独立服务，用于：

- 将用户语音转写为文本
- 作为前端语音输入的后端识别引擎
- 为智能体提供更自然的语音交互入口

### 5.2 语音合成

项目使用 [GPT-SoVITS](https://github.com/RVC-Boss/GPT-SoVITS) 作为语音合成能力来源。

它主要用于：

- 将智能体生成的文本回复转换为语音
- 为数字人提供播报音频
- 支撑个性化音色或角色化表达

如果你希望数字人的声音与角色形象保持一致，GPT-SoVITS 是很适合接入的一层。

## 6. 推荐运行顺序

为了方便读者理解，这里给出一个推荐的本地启动顺序：

### 第一步：启动 `CBT`

进入 `CBT` 目录，安装依赖并启动 FastAPI 服务。根据当前仓库说明，示例启动方式如下：

```bash
python -m pip install -e .
uvicorn app.main:app --reload
```

如果 `CBT` 依赖外部大模型接口，请通过环境变量配置相应的 API Key。

### 第二步：启动 `digital_human`

进入 `digital_human` 目录，按其 README 准备 Python、CUDA、模型权重和推流环境，然后启动数字人服务。

它通常负责：

- 接收文本或语音驱动
- 生成数字人音视频
- 通过 WebRTC 或 RTMP 向前端输出

### 第三步：部署 ASR 与 TTS

分别部署：

- SenseVoice：负责语音识别
- GPT-SoVITS：负责语音合成

你可以将这两部分作为独立服务运行，也可以封装进后端统一调度。

### 第四步：启动 `fronted`

进入 `fronted` 目录后：

```bash
npm install
```

然后使用 `HBuilderX` 打开项目进行运行或打包。

前端启动前建议检查以下文件：

- `App.vue`：确认当前启用的人设配置文件
- `config/open_source_service_config.js`：填写公开版项目中的服务地址
- `config/ai_person_config*.js`：确认数字人播放地址、人设名称和展示配置

## 7. 前端接入要点

在当前 `fronted` 项目中，读者需要重点关注以下内容：

- `App.vue`
  作用：挂载 AI 人设配置与服务配置

- `pages/index/index.vue`
  作用：主页与交互入口

- `pages/ai-video/ai-video.vue`
  作用：数字人视频播放与交互页面

- `config/open_source_service_config.js`
  作用：集中配置 Coze、Ark、本地 LLM、RTC 等服务地址

- `config/ai_person_config*.js`
  作用：定义不同数字人人设与交互参数

如果你计划将整套系统替换为自有后端，可以优先从这几个位置入手。

## 8. 一个更完整的理解方式

你可以将这个项目理解为四层：

- 交互层：`fronted`
- 智能体层：`CBT`
- 语音层：SenseVoice + GPT-SoVITS
- 渲染层：`digital_human`

这四层组合后，系统就具备了从“用户说话”到“数字人回答并播报”的完整闭环。

## 9. 开源建议

如果你准备将项目开源，建议在发布前重点处理以下问题：

- 删除所有真实 API Key、Token、私有域名和内网地址
- 将第三方服务密钥改为环境变量或本地配置
- 将模型权重下载方式写入文档，而不是直接提交大文件
- 补充各模块独立 README，方便开发者分别启动
- 补充 LICENSE 文件
- 补充系统架构图、接口说明和部署说明

如果项目包含心理咨询、情绪陪伴等敏感场景，建议额外加入：

- 使用免责声明
- 数据与隐私说明
- 非医疗建议声明

## 10. 免责声明

本项目主要用于技术研究、产品原型验证与工程实践展示，不构成医疗建议或专业心理治疗方案。若用户存在严重心理危机、精神障碍风险或紧急安全问题，请及时寻求专业医生、心理咨询师或本地应急支持渠道的帮助。

## 11. 致谢

感谢以下开源项目为本系统提供关键能力支持：

- [SenseVoice](https://github.com/FunAudioLLM/SenseVoice)
- [GPT-SoVITS](https://github.com/RVC-Boss/GPT-SoVITS)

如果你后续准备把这个项目整理为完整开源仓库，建议以这份 README 为基础，再继续补充：

- 架构图
- 模块接口文档
- 部署脚本
- 演示视频或截图
- 常见问题（FAQ）
