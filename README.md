# 尤湖沿数据中心

用于整理、分类和维护公开可访问的数据源配置。

## 官方交流

- 尤湖沿交流群：QQ群 **956979768**（欢迎交流使用问题与项目更新）。

## 文件说明

- `config.json`：现有标准 CMS 站点配置（type=1）。
- `my.json`：免扫 4K 与大众影视资源配置，保留上游 TVBox/FongMi JSON 结构。
- `avbox-vod.json`：通用影视 JSON 混合配置，包含标准 CMS（type=1）与 Spider（type=3）点播源；Spider 源仍需客户端支持对应协议及 JAR。
- `catalog.json`：统一来源目录。
- `spider/manifest.json`：自定义爬虫清单，记录客户端运行要求、来源和验证状态。
- `spider/README.md`：爬虫程序的接入与更新说明。

## 爬虫方案

采用 **TVBox / 影视仓常见配置结构 + Java JAR 爬虫运行包** 的维护方式：

1. JSON 配置负责声明爬虫入口、站点名称和扩展参数。
2. JAR 负责实现客户端需要的爬虫类；仅添加 JSON 条目并不能凭空生成爬虫功能。
3. 配置文件与 JAR 分开版本管理，更新时记录版本和检测状态。
4. 先以影视仓为主要兼容目标，再对支持相同 Spider 协议的 TVBox 分支逐一验证。

咕噜（`csp_Gulu`）和橘汁（`csp_AppDrama` / `csp_AppDrama2`）已列入待接入清单。**目前只是登记了公开配置线索，尚未验证所需 JAR、扩展参数和实际播放，不能当作可直接导入即用。**

`avbox-vod.json` 保留原订阅地址，现合并仓库标准 CMS 配置与原有 Spider 点播源，供支持 TVBox/FongMi 类 JSON 的客户端使用。type=1 通常具有更广泛的客户端兼容性；type=3 依赖 Spider 协议和匹配 JAR，不能承诺所有客户端均支持。尚未在所有客户端逐条搜索、播放验证。公开快照中未找到可核验的“豆丁免扫”爬虫条目，因此没有伪造添加。

## 使用原则

- 优先收录无需登录、无需绑定网盘即可使用的来源。
- 明确区分可直接播放、仅供搜索、需要额外授权或依赖第三方服务的来源。
- 不把网盘搜索结果标记为可直接播放。
- 每条来源记录检测日期和状态；未实测的项目不会标记为“可用”。
- 仅整理公开来源，请遵守来源网站的版权、许可和当地法律要求。

## 状态说明

| 状态 | 含义 |
| --- | --- |
| `untested` | 尚未实测 |
| `working` | 最近检测通过 |
| `unstable` | 偶尔可用或不稳定 |
| `offline` | 已确认失效 |

## 更新方式

配置更新后，客户端重新加载远程 JSON 即可获取新配置；type=3 爬虫逻辑或客户端接口发生变化时，还必须同步更新兼容的 JAR。仓库不会把“JSON 已更新”误报成“爬虫已更新”。

## AVBox 自动维护后台

- **运行与手动执行：** [GitHub Actions 巡检后台](https://github.com/huqingci1234/youhuyan-data-center/actions/workflows/avbox-maintenance.yml)
- **巡检报告：** [avbox-health.json](https://raw.githubusercontent.com/huqingci1234/youhuyan-data-center/main/avbox-health.json)
- **客户端订阅：** [avbox-vod.json](https://raw.githubusercontent.com/huqingci1234/youhuyan-data-center/main/avbox-vod.json)

后台每 30 分钟运行一次，也支持在 Actions 页面手动运行。巡检脚本会检查可从配置中识别出的站点地址；若发现明确失效的地址组，会尝试从最近 15 天内更新的公开 TVBox 配置中补入新的 type=3、标注 4K/高清/超清的候选源。现有源不会自动删除或改名，补源前会去重并校验 JSON 结构。

**检测边界：** 部分 CSP 爬虫没有可直接探测的 URL，会列为 unknown；HTTP 连通不等于客户端能搜索、取播放地址或正常播放，也不等于实际视频达到 4K。候选源需在 AVBox 真机复测。GitHub Actions 定时任务可能因平台排队而延迟，不承诺“失效瞬间”自动修复。


## FongMi 官方版本镜像

- **自动同步工作流：** [FongMi 官方版本自动同步](https://github.com/huqingci1234/youhuyan-data-center/actions/workflows/fongmi-release-sync.yml)
- **最新版本信息：** [fongmi-latest.json](https://raw.githubusercontent.com/huqingci1234/youhuyan-data-center/main/fongmi-latest.json)
- **镜像下载 Releases：** [FongMi 镜像版本](https://github.com/huqingci1234/youhuyan-data-center/releases)
- **官方上游：** [FongMi/Release](https://github.com/FongMi/Release)
- **项目源码与 GPL-3.0 许可：** [FongMi/TV](https://github.com/FongMi/TV)

该任务独立于 AVBox 巡检，不修改现有影视 JSON、Spider、JAR 或巡检脚本。每 6 小时检查一次官方最新 Release，也支持手动运行；下载 APK 后校验上游提供的 SHA-256（若上游提供），再上传到本仓库的 GitHub Releases，并更新 `fongmi-latest.json`。如果上游没有可用 APK、下载失败或校验不通过，本轮会失败退出，不更新最新版本元数据，保留此前成功版本。镜像为非官方副本，版本说明保留上游信息，并附项目 GPL-3.0 许可文本及源码仓库链接。
