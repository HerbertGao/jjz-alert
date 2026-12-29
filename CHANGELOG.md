# Changelog

版本号来源是 `jjz_alert/__version__`。开发版 PR 在合并前写入对应小节。

`v2.5.0` 及更早的发布没有写入本文件，见
[GitHub Releases](https://github.com/HerbertGao/jjz-alert/releases)。

## [2.9.0] - 2026-12-29

### 新功能
- feat(mcp): 同进程 Streamable HTTP MCP 与进京证只读工具 (#184) (2149427)

### 性能与重构
- perf(ci): 去掉覆盖率任务中的重复测试与产物上传 (#186) (1a87f2b)

### 其他
- chore(deps): bump apscheduler from 3.11.3 to 3.11.4 (#183) (5922936)
- chore(deps-dev): update tox requirement from >=4.70.0 to >=4.71.1 (#182) (4f340cf)
- chore(deps): update fakeredis requirement from >=2.41.0 to >=2.42.0 (#181) (7adb5a1)
- chore(deps-dev): update tox requirement from >=4.68.3 to >=4.70.0 (#180) (991bc49)
- chore(deps): update redis requirement from >=8.2.0 to >=8.2.1 (#178) (2f8a6cc)
- chore(deps): bump pyyaml from 6.0.4 to 6.0.5 (#179) (22a1a6d)
- chore(deps): bump github/codeql-action from 4.39.6 to 4.39.7 (#177) (d4dac00)
- chore(ci): bump ty pin to 1.5.0 (#176) (479683b)
- chore(deps-dev): update black requirement from >=26.10.1 to >=26.12.0 (#174) (a0ad67f)
- chore(deps): update apprise requirement from >=2.3.0 to >=2.4.0 (#173) (d0cb263)
- chore(deps-dev): update tox requirement from >=4.67.20 to >=4.68.3 (#175) (ad9e0cc)
- chore(deps): bump github/codeql-action from 4.39.5 to 4.39.6 (#171) (5a759de)
- chore(deps): bump curl-cffi from 0.17.0 to 0.17.1 (#172) (9c7825a)
- chore(ci): bump ty pin to 1.4.0 (#170) (a39a5e4)
- chore(deps-dev): update tox requirement from >=4.67.16 to >=4.67.20 (#169) (1d53b8b)
- chore(deps): bump Astral ty from 1.1.0 to 1.2.0 (#168) (4cc365a)
- chore(deps): 将开发依赖 ty 固定版本从 1.0.0 升级到 1.1.0 (#167) (8ba8b1c)
- ci: 接入 Astral ty 1.0.0 类型检查与诊断 baseline (#166) (7787498)
- chore(deps): update redis requirement from >=8.1.0 to >=8.2.0 (#162) (a81bcc9)
- chore(deps): update fakeredis requirement from >=2.40.0 to >=2.41.0 (#164) (64aa666)
- chore(deps-dev): update httpx requirement from >=0.28.1 to >=0.29.0 (#163) (c85fe05)
- chore(deps-dev): update tox requirement from >=4.67.15 to >=4.67.16 (#161) (b0a05c3)
- chore(deps): update apprise requirement from >=2.2.0 to >=2.3.0 (#165) (01b8fba)
- chore(deps): bump github/codeql-action from 4.39.4 to 4.39.5 (#160) (97b5caa)
- chore(deps-dev): update tox requirement from >=4.67.13 to >=4.67.15 (#159) (1608cdc)
- chore(deps): bump github/codeql-action from 4.39.3 to 4.39.4 (#158) (7480ec4)
- chore(deps): bump python from 3.14-slim to 3.15-slim (#153) (b8d52e3)
- chore(deps): 将 PyYAML 从 6.0.3 升级到 6.0.4 (#157) (a62b3d6)
- chore(deps): update gmqtt requirement from >=0.8.0 to >=0.10.0 (#152) (d767c38)
- chore(deps-dev): update httpx requirement from >=0.27.0 to >=0.28.1 (#154) (90d8dee)
- chore(deps): update pytest-asyncio requirement from >=1.4.1.post1 to >=1.5.0 (#155) (0798c40)
- chore(deps): update apprise requirement from >=2.1.0 to >=2.2.0 (#156) (733eb78)

## [2.8.0] - 2026-11-12

### 新功能
- feat(api): 查询接口返回剩余次数、审核原因和当日限行 (32e4a3d)

### 其他
- docs: 将 CLAUDE.md 更新为 AGENTS.md 并明确 PR 与发版约定 (#149) (c61e2fd)

## [2.7.0] - 2026-11-12

### 其他
- 增加按令牌绑定车牌的最新进京证查询接口 (#147) (a136d92)
- chore(deps-dev): update tox requirement from >=4.67.4 to >=4.67.13 (#146) (e268151)
- chore(deps): update pytest-asyncio requirement (#145) (d4c2463)
- chore(deps): bump github/codeql-action from 4.39.1 to 4.39.3 (#144) (ce40c0e)
- chore(deps): bump curl-cffi from 0.16.3 to 0.17.0 (#139) (668bd47)
- chore(deps): update pytest requirement from >=9.1.1 to >=9.2.0 (#142) (2231695)
- chore(deps): update apprise requirement from >=2.0.1 to >=2.1.0 (#143) (9e43688)
- chore(deps): update pytest-asyncio requirement from >=1.4.0 to >=1.4.1 (#141) (366ac5e)
- chore(deps-dev): update tox requirement from >=4.67.1 to >=4.67.4 (#140) (cb75e52)

## [2.6.0] - 2026-10-30

### 其他
- 限行：主接口失败时用交警 App getRuleWithWeek 作备用 (#137) (b304cd6)

## [2.5.2] - 2026-10-30

### 修复
- fix(renew): forward rylx from getJsrxx to applyCheckNum (#135) (cf7a675)

## [2.5.1] - 2026-10-27

### 修复
- fix: coerce Apprise notify results to bool in url_results (#132) (1475685)

### 其他
- ci(release): master 推送自动开开发版 PR，合并后发布 (#133) (20c0749)
- chore(deps): update gmqtt requirement from >=0.7.0 to >=0.8.0 (#126) (5891ed2)
- chore(deps): bump github/codeql-action from 4.39.0 to 4.39.1 (#131) (2a8cba4)
- chore(deps-dev): update tox requirement from >=4.65.2 to >=4.67.1 (#129) (2eb1f21)
- chore(deps-dev): update black requirement from >=26.5.1 to >=26.10.1 (#130) (5a78b25)
- chore(deps): update aiohttp requirement from >=3.14.4 to >=3.14.5 (#128) (c449377)
- chore(deps): update fakeredis requirement from >=2.39.0 to >=2.40.0 (#127) (0591d77)
- chore(deps): bump github/codeql-action from 4.37.9 to 4.39.0 (#124) (3621c70)
- chore(deps): update pytest-mock requirement from >=3.15.1 to >=3.17.0 (#119) (67d2a13)
- chore(deps): update apprise requirement from >=1.13.1 to >=2.0.1 (#120) (3a4c2c3)
- chore(deps): update fakeredis requirement from >=2.37.1 to >=2.39.0 (#116) (5ec9d49)
- chore(deps): update aiohttp requirement from >=3.14.3 to >=3.14.4 (#122) (adac7df)
- chore(deps-dev): update tox requirement from >=4.61.2 to >=4.65.2 (#123) (49e4029)
