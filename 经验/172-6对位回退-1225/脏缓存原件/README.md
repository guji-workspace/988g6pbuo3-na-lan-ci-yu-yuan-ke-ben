# 172 页第 6 列：脏缓存与干净缓存三张列图原件（12-25）

- `共享缓存_脏/`：工作区 `cache/01/{column_raw,column_banded,column_image}/p0172c06.png`，用 `cp -p` 保留 mtime；
- `干净_空缓存重生成/`：独立空缓存（GUJI_CACHE_DIR=/tmp/cacheS2，--pages 172 --from row_segment --force）重生成的同名文件（mtime 是重生成时间，不是缓存原时间）；
- `记录_mtime_sha_页戳.txt`：两边三张图的 mtime／大小／sha256 前缀，以及各类缓存 p0172 的页戳。**要点：column_image 的页戳两边相同（84e7c0ca…+8961555a…），图内容却不同**，所以页戳分不出脏与干净。
- `共享缓存对干净_逐页差异.json`：把共享缓存 `cache/01` 与全册独立重切的缓存 `/tmp/cacheF/01` 逐文件比（md5），只比两边都有的文件：column_raw／banded／image 各 1823 个相同；**只有 3 页不同：162 页第 1–6 列（00:16–00:17 写）、171 页第 3 列（00:20／06:08）、172 页第 6 列（raw 07:03、banded 00:20、image 07:10）**。另有 166 个文件在独立缓存里没有（没比）。
