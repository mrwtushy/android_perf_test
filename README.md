# Android APP 性能测试平台

企业级 Android APP 性能测试平台，支持自动化 Monkey 压测、性能数据采集与分析报告生成。

## 功能特性

- 自动运行 Monkey 压测
- 自动采集 CPU / Memory / FPS / Logcat 数据
- 自动生成 CSV 数据文件
- 自动生成 HTML 性能报告
- 自动生成性能图表

## 技术栈

- Python 3.11+
- ADB (Android Debug Bridge)
- Monkey (Android 压力测试工具)
- pandas (数据处理)
- matplotlib (图表生成)
- Jinja2 (报告模板)

## 项目结构

```
android_perf_test/
├── config/           # 配置管理
├── controller/       # 控制层
├── collector/        # 数据采集层
├── service/          # 业务服务层
├── analyzer/         # 数据分析层
├── report/           # 报告输出层
├── utils/            # 工具模块
├── model/            # 数据模型
├── tests/            # 单元测试
└── output/           # 输出目录
```

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 配置说明

编辑 `config/config.yaml` 配置文件，设置测试参数。

### 运行测试

```bash
python main.py
```

## 配置说明

### 全局配置
- `log_level`: 日志级别 (DEBUG/INFO/WARNING/ERROR)
- `output_dir`: 输出目录路径
- `report_template`: 报告模板路径

### ADB 配置
- `adb_path`: ADB 工具路径
- `timeout`: 命令超时时间(秒)
- `polling_interval`: 轮询间隔(毫秒)

### Monkey 配置
- `package`: 被测应用包名
- `count`: 事件数量
- `throttle`: 事件间隔(毫秒)
- `seed`: 随机种子

### 采集器配置
- `cpu.enabled`: 是否启用 CPU 采集
- `cpu.interval`: CPU 采集间隔(毫秒)
- `memory.enabled`: 是否启用内存采集
- `memory.interval`: 内存采集间隔(毫秒)
- `fps.enabled`: 是否启用 FPS 采集
- `fps.interval`: FPS 采集间隔(毫秒)
- `logcat.enabled`: 是否启用 Logcat 采集

## 输出文件

- `output/csv/`: 性能数据 CSV 文件
- `output/html/`: HTML 报告文件
- `output/logs/`: 日志文件

## 许可证

MIT License
