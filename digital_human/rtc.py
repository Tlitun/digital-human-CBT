
import av
import cv2
import soundfile as sf
import numpy as np
from av import AudioFrame
from av.video.frame import VideoFrame

rtmp_url = "rtmp://198946.push.tlivecloud.com/live/live?txSecret=0dd7d2027cafd1b34f96ee0e69e541c1&txTime=66607613"  # 替换为你的RTMP服务器URL和流密钥
whip_url = "http://webrtcpush.tlivesource.com/webrtc/v2/whip"
authorization = "webrtc://198946.push.tlivecloud.com/live/webrtc?txSecret=567a0517b070eaee458790a39eed2866&txTime=667EB653"
srt_url = "srt://198946.push.tlivecloud.com:9000?streamid=#!::h=198946.push.tlivecloud.com,r=live/test,txSecret=35541bc1bee797dfc18d6d19d6f287ee,txTime=666C076D"
class RTMPPublisher:
    def __init__(self, rtmp_url, width=450, height=450, fps=25, audio_rate=16000, method="rtmp",authorization=None):
        if method=="srt":
            self.output_container = av.open(rtmp_url, mode='w', format='mpegts')
        elif method=="rtmp":
            self.output_container = av.open(rtmp_url, mode='w', format='flv')
        elif method=="whip":
            self.output_container = av.open(rtmp_url, format='whip', mode='w', options={'authorization': authorization})
            # self.output_container = av.open(rtmp_url, mode='w', format='flv')
        else:
            raise "error"
        self.output_video_stream = self.output_container.add_stream('libx264', rate=fps)
        self.output_video_stream.width = width
        self.output_video_stream.height = height
        self.output_video_stream.pix_fmt = 'yuv420p'
        self.output_audio_stream = self.output_container.add_stream('aac', rate=audio_rate)
        self.output_audio_stream.sample_rate = audio_rate

    def stream_to_rtmp(self, audio_frame, video_frame):
        # 为输出创建视频和音频流，并配置编码器
        video_packet = self.output_video_stream.encode(video_frame)
        audio_packet = self.output_audio_stream.encode(audio_frame)
        self.output_container.mux(video_packet)
        self.output_container.mux(audio_packet)

    def stream_to_srt(self, audio_frame, video_frame):
        # 为输出创建视频和音频流，并配置编码器
        video_packet = self.output_video_stream.encode(video_frame)
        audio_packet = self.output_audio_stream.encode(audio_frame)
        self.output_container.mux(video_packet)
        self.output_container.mux(audio_packet)

    @staticmethod
    def read_wav_and_split(file_path, segment_duration_ms=25):
        # 读取WAV文件，确保音频数据为float32格式
        data, samplerate = sf.read(file_path, dtype='float32')

        # 计算每个小段的样本数
        samples_per_segment = int((samplerate / 1000) * segment_duration_ms)

        # 计算总共可以切分出多少个完整的小段
        num_segments = len(data) // samples_per_segment

        # 切分音频数据
        segments = np.array_split(data[:num_segments * samples_per_segment], num_segments)
        # frame = segments
        # frame = (frame * 32767).astype(np.int16)

        return np.array(segments, dtype=np.float32)


if __name__ == '__main__':



    # 使用示例
    pusher = RTMPPublisher(whip_url,method="whip",authorization=authorization)
    file_path = 'audio.wav'  # 替换为你的WAV文件路径
    segments = pusher.read_wav_and_split(file_path)
    # videp = read_first_frame_as_videoframe("Obama_3.mp4")
    index = 0
    rgbs = []
    # 打开视频文件
    cap = cv2.VideoCapture('Obama_3.mp4')
    while True:
        # 读取一帧
        ret, frame = cap.read()
        if not ret or frame is None:
            break
        else:
            print("Frame shape:", frame.shape)
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            rgbs.append(frame_rgb)
    cap.release()

    for i,j in enumerate(rgbs):
        v = VideoFrame.from_ndarray(j, format='rgb24')
        audio_frame = (segments[i] * 32767).astype(np.int16)
        new_frame = AudioFrame(format='s16', layout='mono', samples=audio_frame.shape[0])
        new_frame.planes[0].update(audio_frame.tobytes())
        new_frame.sample_rate = 16000
        pusher.output_container.mux(pusher.output_container.encode(v))

        pusher.output_container.mux(pusher.output_container.encode(new_frame))
        index += 1
        new_frame = AudioFrame(format='s16', layout='mono', samples=audio_frame.shape[0])
        new_frame.planes[0].update(audio_frame.tobytes())
        new_frame.sample_rate = 16000
        pusher.output_container.mux(pusher.output_container.encode(new_frame))
        index += 1

    # print(segments.dtype)
    # print(segments[0].shape)
#     # print(segments)
#     # print("Segments shape:", segments.shape)  # 打印出切分后的小段形状
# cd /home/user/.conda/envs/nerfstream/bin/../lib/
# mv libstdc++.so.6 libstdc++.so.6.old
# ln -s /usr/lib/x86_64-linux-gnu/libstdc++.so.6 libstdc++.so.6

