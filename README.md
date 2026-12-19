# dsh-image-doctor

在把图片交给模型、做 3D 重建、或者做立牌之前，先查一眼：**它是真透明，还是画上去的棋盘格？**

很多网图看着是透明 PNG，其实棋盘格已经烘焙进 RGB，没有 alpha 通道。直接去抠图，白围裙、白袜子会和格子粘在一起，后面全废。

## 安装

```powershell
plugin_manager install_bundle target="D:\path\to\dsh-image-doctor"
```

装完会有工具 `image_doctor`。

## 用法

```text
image_doctor path="D:\assets\character.png"
image_doctor path="D:\assets\character.png" json=true
```

输出会告诉你：

- 格式、尺寸、是否带 alpha
- 透明像素占比、四角 alpha
- 背景判断：真透明 / 疑似烘焙棋盘格 / 纯白 / 深色纯色 / 未识别
- 白衣服有没有和背景融合的风险

## 它不做什么

- 不抠图，不改图，不上传。
- 判断基于边缘颜色和透明度，不是万能的；模糊、渐变背景需要人工确认。
- 只读本地图片，不联网。

## 依赖

Python 3 + Pillow + numpy。默认会用 DSH 运行时里的 Python；也可以用环境变量 `IMAGE_DOCTOR_PYTHON` 指定。

## License

MIT
