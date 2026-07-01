# 词书

一个基于 PyQt6 的宋词阅读应用，支持今日推荐、搜索、收藏、标签和笔记。

## 本地运行

```bat
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
run_app.bat
```

## 测试

```bat
test.bat
```

## 打包 Windows exe

```bat
build_exe.bat
```

打包结果会生成在：

```text
dist\SongCi\SongCi.exe
```

运行时需要保留整个 `dist\SongCi` 文件夹，不要只复制单个 exe。
