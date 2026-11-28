按层次列举，从“底层搜索方法”到“多阶段检索策略”，一共 **20 多种**。每条我都标注了在你当前环境的可用位置（`langchain_core` / `langchain_classic` / `langchain_community`）。

---

## 第 1 层：向量库的搜索方法（以你用的 Chroma 为例）

我实测了你环境里 Chroma 提供的全部搜索方法：

```
similarity_search                 similarity_search_with_score
similarity_search_with_relevance_scores   similarity_search_by_vector
max_marginal_relevance_search     search(search_type=...)
hybrid_search（Chroma 1.1 新增）   similarity_search_by_image（多模态）
similarity_search_with_vectors    get / get_by_ids（按 id 取）
```

| 方法 | 返回 | 说明 |
|---|---|---|
| `similarity_search(q, k)` | `list[Document]` | 纯向量相似度 top-k，最常用 |
| `similarity_search_with_score(q, k)` | `list[(Document, score)]` | 带**距离**分值，Chroma+cosine 时**越小越像** |
| `similarity_search_with_relevance_scores(q, k)` | `list[(Document, score)]` | 归一化成 **0~1，越大越像** |
| `similarity_search_by_vector(vec, k)` | `list[Document]` | 你已经算好向量时用（避免重复 embedding） |
| `max_marginal_relevance_search(q, k, fetch_k, lambda_mult)` | `list[Document]` | **MMR**：兼顾相关性和多样性，去重效果好 |
| `search(q, search_type=..., **kwargs)` | `list[Document]` | 统一入口，`search_type` 可选 `similarity` / `mmr` / `similarity_score_threshold` |
| `hybrid_search(...)` | `list[Document]` | 向量 + 全文混合检索（Chroma 1.5+） |
| `similarity_search_by_image(...)` | `list[Document]` | 多模态：用图片查图片/文本 |

实测分值差异（同一个问题）：

```
② with_score:      score=0.3764   ← 距离，越小越好
③ relevance_scores: rel=0.6236    ← 相似度，越大越好（1 - 距离）
```

**这两个千万别混用**，做阈值过滤时用错方向会把“最像的”全过滤掉。

### 过滤（不是独立的搜索方法，但影响结果）

```python
vs.similarity_search(q, k=3, filter={"source": "刘德华.text"})
vs.similarity_search(q, k=3, filter={"$and": [{"source": "..."}, {"page": {"$gt": 2}}]})
```

Chroma 的 `where` 语法支持 `$eq/$ne/$gt/$lt/$in/$and/$or`，这是“结构化过滤 + 向量检索”的组合。

---

## 第 2 层：Retriever 包装（`as_retriever`）

```python
retriever = vs.as_retriever(search_type="similarity", search_kwargs={"k": 3})
```

| `search_type` | 关键参数 | 行为 |
|---|---|---|
| `similarity`（默认） | `k`、`filter` | 纯 top-k |
| `mmr` | `k`、`fetch_k`、`lambda_mult` | 先取 `fetch_k` 条候选，再选 `k` 条多样结果；`lambda_mult` 越小越多样 |
| `similarity_score_threshold` | `k`、`score_threshold` | 低于阈值的直接丢弃（替代被删的 `SimilarityScoreThresholdRetriever`） |

区别的本质：**`as_retriever` 把搜索变成 Runnable**，能 `retriever | prompt | model`、能包成 Agent 工具、能被高级检索器组合。

---

## 第 3 层：多阶段检索策略（第 11 章那批 + 更多）

| 检索器 | 干什么 | 导入位置（你的环境） |
|---|---|---|
| `MultiQueryRetriever` | 让 LLM 把一个问题改写成多个查询，合并去重 → 提高召回 | `langchain_classic.retrievers` |
| `ContextualCompressionRetriever` | 检索后**压缩**：只保留与问题相关的句子 | `langchain_classic.retrievers` |
| ├ `LLMChainExtractor` | 用 LLM 抽相关片段（贵但准） | `...retrievers.document_compressors` |
| ├ `LLMChainFilter` | 用 LLM 判断整篇留不留 | 同上 |
| └ `EmbeddingsFilter` | 用向量相似度过滤低分文档（便宜） | 同上 |
| `EnsembleRetriever` | **混合检索**：向量 + BM25 按权重融合 | `langchain_classic.retrievers` |
| `SelfQueryRetriever` | 把“2023 年刘德华的电影”拆成 **查询词 + 元数据过滤** | `langchain_classic.retrievers` |
| `ParentDocumentRetriever` | 用**小块**检索，返回**大块**（父文档），解决“切太碎” | `langchain_classic.retrievers` |
| `MultiVectorRetriever` | 一篇文档生成多个向量（摘要/子问题），提高命中 | `langchain_classic.retrievers` |
| `TimeWeightedVectorStoreRetriever` | 检索时给**新文档**加权（时间衰减） | `langchain_classic.retrievers` |
| `BM25Retriever` | 纯**关键词**检索（精确匹配型号/人名强） | `langchain_community.retrievers` |
| `TFIDFRetriever` / `SVMRetriever` / `KNNRetriever` | 传统 sklearn 检索，适合小数据 | `langchain_community.retrievers` |
| `WebResearchRetriever` | 联网搜索 + 检索 | `langchain_community.retrievers` |
| `FlashrankRerank` | **精排**：小模型重排序 top-n | `langchain_community.document_compressors` |
| `CohereRerank` | 精排：Cohere API | 需装 `langchain-cohere` |
| `LongContextReorder` | 把最相关的放在 prompt 的**首尾**（模型注意力更强） | `langchain_community.document_transformers` |
| `create_retriever_tool` | 把 retriever 包成 **Agent 工具**（agentic RAG） | `langchain_core.tools.retriever` |

> 注意：`TimeWeightedVectorStoreRetriever` 不在 community（我实测过），在 `langchain_classic.retrievers`。

---

## 各类“区别”的本质

### ① 召回 vs 精排

```
召回（Recall）：先把可能相关的捞出来      → similarity / MMR / 混合检索
精排（Rerank）：再判断谁真的最相关        → FlashrankRerank / CohereRerank
```

只做召回的问题是“k 条里可能有噪音”；只做精排的问题是“候选里没有就永远排不出来”。**两段式**是生产标准做法。

### ② 单查询 vs 多查询

| | 单查询 | 多查询 |
|---|---|---|
| 代表 | similarity | `MultiQueryRetriever` |
| 优点 | 快、便宜 | 召回高，能覆盖同义表达 |
| 缺点 | 用户问法刁钻就漏 | 多一次 LLM 调用 |

### ③ 纯向量 vs 关键词 vs 混合

| | 强项 | 弱项 |
|---|---|---|
| 向量检索 | 语义相近（“代表作”≈“演过什么”） | 精确匹配差（型号 `Mate60`、人名） |
| BM25/关键词 | 精确命中 | 不懂同义/口语 |
| `EnsembleRetriever` | 两者兼顾 | 参数调优（权重）更麻烦 |

### ④ 相关性 vs 多样性

| | similarity | MMR |
|---|---|---|
| 结果 | 最像的 k 条 | 既像又**彼此不同**的 k 条 |
| 适合 | 答案集中在少数片段 | 文档被切碎、结果大量重复（你这份“刘德华”文档就很典型） |

### ⑤ 检索粒度

| | 普通 retriever | `ParentDocumentRetriever` |
|---|---|---|
| 检索单位 | chunk | 小块 |
| 返回单位 | chunk | 大块（父文档） |
| 解决 | — | “小块检索准、大块上下文全”的矛盾 |

### ⑥ 语义查询 vs 结构化过滤

`SelfQueryRetriever` 的价值：用户说“2023 年之后刘德华的电影”，普通向量检索只会把整句拿去算相似度；自查询会拆成：

```
query = "刘德华 电影"
filter = {"year": {"$gt": 2023}}
```

---

## 决策指南（按场景选）

| 场景 | 推荐组合 |
|---|---|
| 入门/文档少、问题直白 | `similarity` + `k=3~5` |
| 结果重复、片段雷同 | `mmr`（`fetch_k=20`, `lambda_mult=0.5`） |
| 质量参差、想砍噪音 | `similarity_score_threshold` + `FlashrankRerank` |
| 用户问法口语化、多义 | `MultiQueryRetriever` 或 HyDE |
| 有年份/类别/作者等元数据 | `SelfQueryRetriever` 或 `filter=` |
| 需要精确命中术语/型号 | `EnsembleRetriever`（向量 + BM25） |
| 长文档、切碎丢上下文 | `ParentDocumentRetriever` |
| 时效性强的资讯 | `TimeWeightedVectorStoreRetriever` |
| Agent 自主检索 | `create_retriever_tool(retriever, ...)` |

## 最小对比脚本（可直接跑）

```python
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

emb = HuggingFaceEmbeddings(model_name="BAAI/bge-small-zh-v1.5",
                            encode_kwargs={"normalize_embeddings": True})
vs = Chroma(persist_directory="chroma_db", embedding_function=emb,
            collection_name="liudehua", collection_metadata={"hnsw:space": "cosine"})

q = "刘德华的代表作品"
print(len(vs.similarity_search(q, k=3)))                      # 纯相似
print(len(vs.max_marginal_relevance_search(q, k=3, fetch_k=10)))  # 多样
print(vs.similarity_search_with_relevance_scores(q, k=3))     # 带 0~1 分值
print(len(vs.search(q, search_type="similarity_score_threshold",
                    k=3, score_threshold=0.5)))               # 阈值过滤
```

一句话总结：**“搜索方式”的差异 = 在「召回阶段」用什么信号（向量/关键词/多查询/过滤）、在「排序阶段」用什么规则（相似度/多样性/阈值/重排）、在「返回阶段」给多大粒度（chunk/父文档）。** 你第 11 章讲的就是这套组合拳，只是 1.x 里它们的导入位置变成了 `langchain_classic` / `langchain_community`。