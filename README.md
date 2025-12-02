# RAG Project

```txt
|-- Subdomain: dinkum/Stardew Valley
|   |-- raw/
|       |-- metadata/
|           |-- page_list.json
|       |-- pages/
|           |-- title_1.json
|           |-- title_2.json
|     | -- ... |
|   |-- parsed/
|       |-- infobox/
|           |-- title_1.json
|           |-- title_2.json
|           |-- ...
|       |-- tables/
|           |-- title_1.json
|           |-- title_2.json
|           |-- ...
|       |-- sections/
|           |-- title_1.json
|           |-- title_2.json
|           |-- ...
```

## 1. Crawling Fandom Wiki Data

`{SUBDOMAIN}/raw/metadata/page_list.json`

```json
{
  "theme": "dinkum",
  "url": "https://dinkum.fandom.com/api.php",
  "total_pages": 2242,
  "pages": [
    "A.D.M",
    "ADM",
    "Advanced Cooking Table",
    "Advanced Crafting Table",
    ...
  ],
  "fetched_at": "2025-11-29T03:17:50.148064+00:00"
}
```

`{SUBDOMAIN}/raw/pages/{TITLE}.json`

```json
{
  "theme": "dinkum",
  "title": "Airport",
  "url": "https://dinkum.fandom.com/wiki/Airport",
  "pageid": 5421,
  "revid": 46707,
  "fetched_at": "2025-11-29T03:18:40.128808+00:00",
  "content": {
    "wikitext": "...",
    "html": "...",
  },
  "metadata": {
    "categories": [...],
    "links": [...],
    "templates": [...],
    "images": [...]
  }
}
```

## 2. Parse InfoBox / Tables / Sections

把抓下来的 `wikitext` 转成可处理的结构（例如 JSON 的 `infobox`、各 `section` 文本、表格数据），为后续 chunk 与结构化检索准备。

Fandom 页面大量信息藏在模板/infobox/表格里；把这些结构化能大幅提高检索精确度（比如直接匹配“NPC生日”字段）。行业常用做法是先解析 wikitext，再用 parser 抽模板字段。

`{SUBDOMAIN}/parsed/infobox/{TITLE}.json`

```json
{
  "theme": "dinkum",
  "title": "Airport",
  "url": "https://dinkum.fandom.com/wiki/Airport",
  "pageid": 5421,
  "revid": 46707,
  "fetched_at": "2025-11-29T03:18:40.128808+00:00",
  "parsed_at": "2025-11-29T03:45:12.345678+00:00",
  "content": {
    "infobox": [
        {"title": "Airport", 
        "fields": [
            {"label": "Type", "value": "Building"},
            {"label": "Dimensions", "value": "5x5"},
            ...
        ]}
    ]
  }
}
```

`{SUBDOMAIN}/parsed/tables/{TITLE}.json`

```json
{
  "theme": "dinkum",
  "title": "Airport",
  "url": "https://dinkum.fandom.com/wiki/Airport",
  "pageid": 5421,
  "revid": 46707,
  "fetched_at": "2025-11-29T03:18:40.128808+00:00",
  "parsed_at": "2025-11-29T03:45:12.345678+00:00",
  "content": {
    "tables": [
      {
        "section": "Recipe[\n]",
        "section_index": 2,
        "table": {
          "rows": [
            [
              {
                "text": "Source",
                "colspan": 1,
                "rowspan": 1
              },
              {
                "text": "Deed",
                "colspan": 1,
                "rowspan": 1
              },
                ...
            ],
            ...
            ]
        }
        }
    ]
    }
}
```

其中 `table.rows` 是二维数组，每个 cell 是一个包含 `text`, `colspan`, `rowspan` 的对象。`section` 和 `section_index` 标明该表格所在的章节。

`{SUBDOMAIN}/parsed/sections/{TITLE}.json`

```json
{
  "theme": "dinkum",
  "title": "Airport",
  "url": "https://dinkum.fandom.com/wiki/Airport",
  "pageid": 5421,
  "revid": 46707,
  "fetched_at": "2025-11-29T03:18:40.128808+00:00",
  "parsed_at": "2025-11-29T03:45:12.345678+00:00",
  "content": {
    "sections": [
      {
        "header": "Overview",
        "content": "The player can unlock access to the Island Reef by obtaining the Airport Deed from Fletch from Year 2 after 11 NPCs have moved in. This will put the town into 2,500,000 debt.\n\nIt can be placed anywhere in a 6x5 level area and is able to be moved by talking to Fletch about the town.\n\nThe Airport offers day trips on Sundays and is operated by Nancy."
      },
        ...
    ]
    }
}
```

## Chunking and Embedding

### chunking

```json
{
    "theme": "dinkum",
    "title": "Airport",
    "url": "https://dinkum.fandom.com/wiki/Airport",
    "pageid": 5421,
    "revid": 46707,
    "fetched_at": "2025-11-29T03:18:40.128808+00:00",
    "parsed_at": "2025-11-29T03:45:12.345678+00:00",
    "content": {
        "chunks": [
            {
                "source_type": "text",
                "section_header": "Overview",
                "section_index": 0,
                "paragraph_index": 0,
                "chunk_id": "Airport-text-0000",
                "chunk_index": 0,
                "chunk_size": 174,
                "content": "The player can unlock access to the Island Reef by obtaining the Airport Deed from Fletch from Year 2 after 11 NPCs have moved in. This will put the town into 2,500,000 debt."
            },
            {
                "source_type": "infobox",
                "field_label": "Type",
                "field_value": "Building",
                "infobox_title": "Airport",
                "infobox_index": 0,
                "chunk_id": "Airport-infobox-0000",
                "chunk_index": 0,
                "chunk_size": 14,
                "content": "Type: Building"
            },
            {
                "source_type": "table",
                "section": "Recipe[\n]",
                "section_index": 2,
                "table_index": 0,
                "chunk_type": "table_summary",
                "col_labels": [
                    "Source",
                    "Deed",
                    "Input",
                    "Time",
                    "Output",
                    "Town Debt"
                ],
                "content": "Table under section 'Recipe[\n]' with 1 rows. Columns: Source, Deed, Input, Time, Output, Town Debt.",
                "chunk_id": "Airport-table-0-summary"
            },
            {
                "source_type": "table",
                "section": "Recipe[\n]",
                "section_index": 2,
                "table_index": 0,
                "row_index": 0,
                "col_labels": [
                    "Source",
                    "Deed",
                    "Input",
                    "Time",
                    "Output",
                    "Town Debt"
                ],
                "chunk_type": "table_row",
                "content": "Source: Fletch; Deed: Airport Deed; Input: Building materials required once placed 25 Gum Wood Plank 25 Palm Wood Plank 15 Bag of Cement 10 Iron Bar 10 Copper Bar 10 Quartz Crystal 5 Cloth; Time: 2 nights; Output: Airport; Town Debt: 2500000",
                "kv": {
                    "Source": "Fletch",
                    "Deed": "Airport Deed",
                    "Input": "Building materials required once placed 25 Gum Wood Plank 25 Palm Wood Plank 15 Bag of Cement 10 Iron Bar 10 Copper Bar 10 Quartz Crystal 5 Cloth",
                    "Time": "2 nights",
                    "Output": "Airport",
                    "Town Debt": "2500000"
                },
                "chunk_id": "Airport-table-0-row-0-part-0"
            }
        ...
        ]
    }
}
```

## 配置（dynaconf）

- 项目已添加 `settings.toml`，用于管理不同主题对应的 MediaWiki API URL。
- 优先级：函数参数 -> 环境变量 `RAG_THEME` -> `settings.toml` 中的 `default_theme`。
- 快速使用示例（临时切换主题）：

```bash
# Linux / macOS
export RAG_THEME=necesse
python main.py

# Windows PowerShell
$env:RAG_THEME = 'necesse'
python main.py
```

配置文件位置：项目根目录的 `settings.toml`，示例条目：

```toml
[default]
default_theme = "dinkum"

[default.wiki_urls]
dinkum = "https://dinkum.fandom.com/w/api.php"
necesse = "https://necesse.fandom.com/w/api.php"
```

依赖：在 `requirements.txt` 中添加了 `dynaconf`，运行前请安装依赖：

```bash
pip install -r requirements.txt
```

代码入口示例：`fetch_mediawiki_api.py` 中提供 `get_mediawiki_api_url(theme=None, subdomain=None)` 用于获取主题对应的 API URL。

推荐使用：Alibaba-NLP/gte-large 或 jinaai/jina-embeddings-v3（开源免费、质量高、部署简单、RAG 最常用）。

这两个目前是 开源 SOTA 级别 的文本 embedding 模型，质量几乎等于/优于 OpenAI Embedding 3。

[jinaai/jina-embeddings-v3 · Hugging Face](https://huggingface.co/jinaai/jina-embeddings-v3)

Alibaba GTE GitHub: https://github.com/Alibaba-NLP/GTE
Jina Embeddings GitHub: https://github.com/jina-ai/jina-embeddings
BGE (FlagEmbedding) GitHub: https://github.com/FlagOpen/FlagEmbedding
MTEB Benchmark: https://huggingface.co/spaces/mteb/leaderboard

[GPU support | Docker Docs](https://docs.docker.com/desktop/features/gpu/)
[Installing the NVIDIA Container Toolkit — NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html)

## Reference

**Vector Database**

- [Vector Database Comparison: Pinecone vs Weaviate vs Qdrant vs FAISS vs Milvus vs Chroma (2025) | by Jyoti Dabass, Ph.D. | Tech (AI) Made Easy | Medium](https://medium.com/tech-ai-made-easy/vector-database-comparison-pinecone-vs-weaviate-vs-qdrant-vs-faiss-vs-milvus-vs-chroma-2025-15bf152f891d)












# 总览（流水线一览）

1. 解析 Wikitext → 提取结构化字段（infobox /表格 /段落）
2. 清洗与规范化（去噪、保留 metadata）
3. 分段（chunking）并打标签（section, page, url）
4. 生成 embedding（选择 embedding 模型，并做批量化）
5. 构建向量数据库（Chroma/Pinecone/Weaviate/Qdrant 等）
6. 检索策略 + reranker + query-rewrite（hybrid RAG）
7. 简单评估（小测试集、hallucination 检测）
8. 增量更新策略 & 日常维护

下面逐步展开（每步都带参考资料）。

---

## 1) 解析 Wikitext → 抽取结构化信息（infobox、表格、section）

**目标**：把抓下来的 `wikitext` 转成可处理的结构（例如 JSON 的 `infobox`、各 `section` 文本、表格数据），为后续 chunk 与结构化检索准备。

**为什么**：Fandom 页面大量信息藏在模板/infobox/表格里；把这些结构化能大幅提高检索精确度（比如直接匹配“NPC生日”字段）。行业常用做法是先解析 wikitext，再用 parser 抽模板字段。参考库：`mwparserfromhell` / `wikitextparser`。([Read the Docs][1])

**最小可运行做法（Python）**：

```python
import mwparserfromhell, json

raw = open("dinkum_raw/pages/Abigail.json", encoding="utf-8").read()
wikitext = json.loads(raw)["data"]["parse"]["wikitext"]["*"]

code = mwparserfromhell.parse(wikitext)
# 获取所有模板（比如 infobox）
templates = code.filter_templates()
for t in templates:
    if "infobox" in t.name.lower():
        print(t.name)
        for p in t.params:
            print(p.name.strip(), p.value.strip())
# 获取分节文本
sections = [(sec.title, str(sec)) for sec in code.get_sections(include_lead=True, flat=True)]
```

**参考**：`mwparserfromhell` 官方 repo / docs。([GitHub][2])

---

## 2) 清洗与规范化（去噪、保留 metadata）

**目标**：把原始段落变成「可直接送入 embedding 的干净文本」，同时保留 `title, url, pageid, revision` 等 metadata。

**为什么**：清洗能减少 embedding 的噪声（模板注释、导航、脚注等会污染语义向量）；保存 metadata 能做后续的 source attribution。MediaWiki 的 Parse API 可直接拿到 wikitext / parsed HTML（如需 HTML 清洗也可）。([MediaWiki][3])

**最小可运行做法（实践要点）**：

* 展开模板参数（infobox）到 JSON 字段。
* 去掉 `{{Citation needed}}`、`[[Category:...]]`、导航盒等。
* 将表格转成「字段」或 CSV。
* 输出格式示例（per page）：

```json
{
 "title":"Abigail",
 "url":"https://dinkum.fandom.com/Abigail",
 "pageid":1234,
 "sections":[
   {"heading":"Gifts","text":"Abigail likes Amethyst..."},
   {"heading":"Schedule","text":"..."}
 ],
 "infobox":{"birthday":"Fall 13","likes":["Amethyst"]},
 "fetched_at":"..."
}
```

**参考/实践文章**：MediaWiki Parse API & wikitext parsing 指南。([MediaWiki][3])

---

## 3) 分段（chunking）与打标签（section/page/url）

**目标**：把每个 page 的文本拆成若干 chunk（带 overlap），并为每个 chunk 记录 `page_title, section_heading, chunk_id, char_len, token_estimate`。

**为什么**：合理的 chunk size 是 RAG 的重要超参；太小会丢上下文，太大会浪费上下文窗口并增加成本。行业实践通常从 512–1024 tokens 试起，并对几种大小做对比实验（记录 fidelity / latency）。([LlamaIndex][4])

**最小可运行做法（使用 LangChain / LlamaIndex 的 text splitter 示例）**：

```python
from langchain.text_splitter import RecursiveCharacterTextSplitter

splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
chunks = splitter.create_documents([section_text], metadatas={"title": title, "section": heading})
```

**参考**：LlamaIndex / LangChain 的 chunking 指南与经验文章。([LlamaIndex][4])

---

## 4) 生成 Embeddings（并行化与批量化）

**目标**：对所有 chunk 生成 embedding，并存成向量数据（或批量写入向量 DB）。

**为什么**：高质量 embedding 是检索效果的基石。主流做法：先在 dev 环境用 OpenAI/Cohere 的 embedding（快速验证效果），生产可替换为更便宜的 open-source embedding。OpenAI embedding 文档说明模型选择与调用示例。([OpenAI Platform][5])

**最小可运行做法（并发与批量）**：

* 批量 50–200 个 chunk 一次请求（根据 provider 限制）。
* 并发请求需注意速率限制（加退避重试）。
* 存储：把每个 chunk 的 embedding + metadata 较小 JSON 写入临时文件，再批量 upsert 到 vector DB。

**参考**：OpenAI Embeddings 文档（示例 &速率）。([OpenAI Platform][6])

---

## 5) 选择向量数据库并构建索引（Chroma / Pinecone / Weaviate / Qdrant）

**目标**：把 embedding 存入向量 DB 并可以高效检索（支持过滤 metadata、top-k 查询、多向量距离度量）。

**为什么**：不同 DB 在延迟、可扩展性、过滤能力、部署复杂度上差异明显。实践上：

* 本地原型：Chroma / FAISS；
* 云端/生产：Pinecone / Weaviate / Qdrant（可按预算选择）。([Medium][7])

**最小可运行做法**：

* 开发期：用 Chroma（本地）快速起步。
* 若要对外 demo 或并发访问：Pinecone（管理服务）或 Qdrant（自托管/云）。
  **参考对比**：近期的 Vector DB 比较文章与 Pinecone 文档。([Medium][7])

---

## 6) 检索策略 + Rerank + Query-Rewrite（提高准确率）

**目标**：构建 hybrid 检索（vector + keyword）并在 top-k 上做 rerank，必要时用 query-rewrite/HyDE 提高召回。

**为什么**：单一向量检索在某些精确事实型问题上容易丢失；行业实践常把 BM25/ElasticSearch 与 dense retriever 结合，并用 reranker（Cohere Rerank 等）对 top results 排序，还会尝试 HyDE（先用 LLM 生成“假想文档”再检索）以提升零样本检索。([Medium][7])

**最小可运行做法（架构）**：

1. Query → （可选）LLM rewrite to canonical query（提升检索质量）
2. Run BM25 keyword search (Elastic) + Dense retrieval (vector DB) → merge candidates
3. Rerank top-N using dedicated reranker（Cohere/others）
4. Pass top-k snippets + question to LLM in prompt template（include citations）

**参考**：Cohere rerank docs；HyDE paper（Hypothetical Document Embeddings）。([Cohere Documentation][8])

---

## 7) RAG Prompt 设计与生成（包括 source attribution）

**目标**：把检索到的 snippets 以安全、受控的方式传给 LLM，要求 LLM 在输出中引用来源段落 id/url。

**为什么**：面试时会被问“如何降低 hallucination？”，source attribution + prompt constraints 是常见且有效的做法（并可在 UI 中展示原文片段供用户核验）。LangChain 的 RetrievalQA 是常用实现。([OpenAI Platform][6])

**最小可运行做法（提示模板示例）**：

```
System: You are an assistant answering based on the provided snippets. Always cite the snippet id and url. If answer not found, say "I don't know".
User: {question}
Context: 
[1] {snippet1_text} -- {snippet1_url}
[2] {snippet2_text} -- {snippet2_url}
...
Answer:
```

**参考**：LangChain RetrievalQA 文档 / RAG best practices。([ACL Anthology][9])

---

## 8) 简单评估（构建小测试集并量化）

**目标**：准备 30–100 条领域问题（包含确切 fact、开放性问题），人工标注 ground truth，然后计算 Precision@k、Hallucination rate、Latency。

**为什么**：面试官喜欢看「量化的改进」而不是主观描述；这也是工业实践中常做的 QC 步骤。你可以用简单的脚本对比不同 pipeline（baseline vs hybrid vs rerank）的指标。([LlamaIndex][4])

**最小可运行做法**：

* 采集 50 个典型问题（钓鱼点、NPC 喜好、任务触发等）
* 对每条问题人工评估 model answer 是否正确并记录来源命中
* 输出 confusion matrix / hallucination 比例

参考方法与 chunk size 测试文章（LlamaIndex、blog）。([LlamaIndex][4])

---

## 9) 增量更新策略（watch recent changes & partial re-embed）

**目标**：当 wiki 更新时，只对变化的 page chunk 重新生成 embedding 并 upsert 到向量 DB，避免全量重建。

**为什么**：embedding 调用有成本，增量更新是工业化部署的常见实践。MediaWiki 提供 `recentchanges` 列表，结合 `revision` id 可实现差分更新。([MediaWiki][10])

**最小可运行做法**：

* 定时 job（daily/weekly）调用 `action=query&list=recentchanges`，拿到 changed page list。
* 对变化页面重新 parse → chunk → generate embeddings → upsert。
  **参考**：MediaWiki recentchanges API 与行业增量策略文章。([MediaWiki][10])

---

## 10) 部署与 Demo（快速可见成果）

**目标**：把 RetrievalQA 封成一个小 API（FastAPI），前端用 Streamlit 或 React 做 Demo 页面，演示：输入问题 → 展示答案 + 引用段落链接 + 源文。

**为什么**：面试时在线 Demo 很加分；Streamlit 能快速跑通原型，React 能做更专业的展示。LangChain 有相关教程如何把 QA 部署成简单服务。([ACL Anthology][9])

**最小可运行做法**：

* 后端：FastAPI + LangChain RetrievalQA（暴露 /qa 接口）
* 前端：Streamlit 快速 Demo（只需几行）或 React（更正式）
  **参考**：LangChain 部署示例 & Streamlit 教程。([ACL Anthology][9])

---

# 快速优先级建议（如何在两周内拿出可演示 MVP）

第 1 周（Sprint 1）

* W1D1–2：解析你已抓取的 pages，写 `mwparserfromhell` 的抽取脚本（infobox + sections）。([Read the Docs][1])
* W1D3–4：实现清洗 + chunking（langchain text splitter），存成 `cleaned/documents/*.json`。([Medium][11])
* W1D5–7：批量调用 OpenAI embeddings（或本地测试 embedding），并使用 Chroma 做本地 vector store。([OpenAI Platform][6])

第 2 周（Sprint 2）

* W2D1–2：实现 RetrievalQA（LangChain）并构造 prompt（含 source attribution）。([ACL Anthology][9])
* W2D3–4：做 30 个问题的手动评估（baseline vs your pipeline），记录指标。([LlamaIndex][4])
* W2D5–7：做一个 Streamlit 前端 Demo，展示问答 + 引用片段 + 链接。([LlamaIndex][12])

---

# 参考资料（关键来源，方便你直接阅读/引用）

* MediaWiki API: Parsing / Get contents — 官方文档（如何拿 wikitext & html）。([MediaWiki][13])
* `mwparserfromhell` — Wikitext Python 解析库（实战常用）。([GitHub][2])
* LlamaIndex / LangChain chunking 指南（chunk size 实验与实务建议）。([LlamaIndex][4])
* OpenAI Embeddings docs（模型选择与 API 示例）。([OpenAI Platform][6])
* 向量数据库对比 / 选型（Pinecone / Weaviate / Qdrant / Chroma）。([Medium][7])
* Rerank（Cohere rerank docs）与 HyDE（Hypothetical Document Embeddings）论文（用于 query-rewrite/HYDE 思路）。([Cohere Documentation][8])
* LangChain / RetrievalQA 教程（RAG 实战示例）。([ACL Anthology][9])

---

# 小结（面试要点）

* 面试官会关心三件事：**数据质量（你怎么清洗）→ 检索策略（你如何提高精确率）→ 可验证性（如何量化 / 降低 hallucination）**。
* 上面步骤直接对应这三点：解析→chunking/embeddings→hybrid retrieval + rerank + eval。引用我列的文档/论文可以在面试中为你的技术选择背书。([GitHub][2])

---

如果你愿意，我现在可以：

* 把第 1 步（`mwparserfromhell` 解析 + 抽取 infobox & sections → 输出 cleaned JSON）的完整脚本直接写出来；或者
* 把第 4 步（批量 embeddings + Chroma upsert）的脚本给你；或者
* 把第 6 步（hybrid retrieval + Cohere rerank 示例 pipeline）写成可运行示例。

选一个我立刻写代码给你（并继续附上对应参考文献）。

[1]: https://readthedocs.org/projects/mwparserfromhell/downloads/pdf/develop/?utm_source=chatgpt.com "mwparserfromhell Documentation"
[2]: https://github.com/earwig/mwparserfromhell?utm_source=chatgpt.com "earwig/mwparserfromhell: A Python parser for MediaWiki ..."
[3]: https://www.mediawiki.org/wiki/API%3AGet_the_contents_of_a_page?utm_source=chatgpt.com "API:Get the contents of a page"
[4]: https://www.llamaindex.ai/blog/evaluating-the-ideal-chunk-size-for-a-rag-system-using-llamaindex-6207e5d3fec5?utm_source=chatgpt.com "Evaluating the Ideal Chunk Size for a RAG System using ..."
[5]: https://platform.openai.com/docs/guides/embeddings?utm_source=chatgpt.com "Vector embeddings - OpenAI API"
[6]: https://platform.openai.com/docs/api-reference/embeddings?utm_source=chatgpt.com "API Reference"
[7]: https://medium.com/tech-ai-made-easy/vector-database-comparison-pinecone-vs-weaviate-vs-qdrant-vs-faiss-vs-milvus-vs-chroma-2025-15bf152f891d?utm_source=chatgpt.com "Pinecone vs Weaviate vs Qdrant vs FAISS vs Milvus vs ..."
[8]: https://docs.cohere.com/docs/rerank?utm_source=chatgpt.com "Cohere's Rerank Model (Details and Application)"
[9]: https://aclanthology.org/2023.acl-long.99/?utm_source=chatgpt.com "Precise Zero-Shot Dense Retrieval without Relevance Labels"
[10]: https://www.mediawiki.org/wiki/API%3AAction_API?utm_source=chatgpt.com "API:Action API"
[11]: https://medium.com/%40sayantanmanna840/rag-chunking-strategies-with-llamaindex-optimizing-your-retrieval-pipeline-6fdb9f0d50c2?utm_source=chatgpt.com "RAG Chunking Strategies with LlamaIndex"
[12]: https://www.llamaindex.ai/blog/efficient-chunk-size-optimization-for-rag-pipelines-with-llamacloud?utm_source=chatgpt.com "Efficient Chunk Size Optimization for RAG Pipelines with ..."
[13]: https://www.mediawiki.org/wiki/API%3AParsing_wikitext?utm_source=chatgpt.com "API:Parsing wikitext"
