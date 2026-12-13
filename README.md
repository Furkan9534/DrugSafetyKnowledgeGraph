# Drug Safety Knowledge Graph

## 1. Project Overview

This project develops a Drug Safety Knowledge Graph prototype for drug safety exploration and indication discovery using structured metadata and textual information from the [openFDA Drug Label API](https://open.fda.gov/apis/drug/label/).

The project consists of two main tasks:

- **Task 1 – Structured Knowledge Graph Construction:** Building a knowledge graph from structured openFDA metadata and manually annotated relationships.
- **Task 2 – Text-Based Relationship Extraction:** Extracting therapeutic indications, adverse reactions, and drug interactions from drug label text using rule-based and Large Language Model (LLM)-based methods.

The system combines graph-based data representation, evidence-based relationship extraction, and an interactive web interface.

The main relationship types are:

| Relationship | Description |
|---|---|
| `MANUFACTURED_BY` | Associates a drug with its manufacturer. |
| `TREATS` | Associates a drug with a therapeutic indication. |
| `CAUSES` | Represents an adverse reaction reported in a drug label. |
| `INTERACTS_WITH` | Represents a reported interaction between drugs or substances. |

**Important:** This project is a research prototype. It is not intended for clinical decision-making, diagnosis, or as a substitute for professional medical advice.

---

## 2. Data Sources

The primary data source is the openFDA Drug Label API.

### 2.1 Structured Metadata

The following metadata fields are used:

- `openfda.brand_name`
- `openfda.generic_name`
- `openfda.manufacturer_name`
- `openfda.product_type`

### 2.2 Drug Label Text Sections

Task 2 focuses on the following textual sections:

- `indications_and_usage`
- `adverse_reactions`
- `drug_interactions`

The `warnings` section is also available in the original dataset and may support future extensions.

### 2.3 Task 1 Dataset

The initial dataset was prepared from 400 downloaded drug label records.

| Dataset information | Value |
|---|---:|
| Original downloaded records | 400 |
| Selected records | 300 |
| Accepted records | 300 |
| Skipped records | 0 |
| Manual annotations | 24 |
| Annotation source records | 3 FDA labels |

The selected dataset is stored in:

`data/processed/openfda_nsaid_labels_300.json`

The record processing report is stored in:

`data/processed/record_processing_report.json`

### 2.4 Task 2 Dataset

Task 2 uses drug label passages extracted from the selected textual sections.

The processed passage dataset contains 6,530 passages.

A separate evaluation sample of 50 passages was prepared:

| Section | Number of passages |
|---|---:|
| Indications and Usage | 17 |
| Adverse Reactions | 17 |
| Drug Interactions | 16 |
| **Total** | **50** |

---

## 3. Project Architecture

The project is organized into two main tasks and a shared query interface.

### 3.1 Task 1 – Structured Knowledge Graph

Task 1 transforms structured metadata and manually annotated relationships into graph entities and edges.

The graph is implemented using NetworkX `MultiDiGraph`.

The exported graph files are:

- `output/drug_safety_knowledge_graph.graphml`
- `output/drug_safety_knowledge_graph.json`

### 3.2 Task 2 – Text-Based Relationship Extraction

Task 2 extracts candidate relationships from drug label passages.

Two extraction approaches are implemented:

1. Rule-Based Extraction (v11)
2. LLM-Based Extraction using Qwen 3.5 4B through Ollama

The extraction process focuses on:

- Therapeutic indications (`TREATS`)
- Adverse reactions (`CAUSES`)
- Drug interactions (`INTERACTS_WITH`)

Each candidate is associated with its source passage and evidence information.

### 3.3 Backend Integration

The backend query engine loads the following main data sources:

- `output/drug_safety_knowledge_graph.graphml`
- `data/processed/task2_rule_based_candidates_v11.json`
- `data/processed/task2_passages.json`

Task 1 graph data and Task 2 candidate data are loaded separately and combined at the query-engine level.

**Task 2 candidates are not physically inserted into the exported Task 1 GraphML file.** The backend provides a unified query interface over both sources.

### 3.4 Web Interface

The interactive web application consists of:

- FastAPI backend
- Angular frontend
- Knowledge graph query engine
- Evidence inspection functionality

The interface provides five research queries (Q1–Q5).

---

## 4. Task 1 – Knowledge Graph Construction

### 4.1 Node Types

| Node | Description |
|---|---|
| Drug | Represents a drug or drug product. |
| Manufacturer | Represents the manufacturer. |
| Disease | Represents an indicated disease or medical condition. |
| SideEffect | Represents a reported adverse reaction. |

### 4.2 Relationship Types

| Relationship | Description |
|---|---|
| `MANUFACTURED_BY` | Drug is associated with a manufacturer. |
| `TREATS` | Drug is indicated for a disease or condition. |
| `CAUSES` | Drug label reports an adverse reaction. |

The `CAUSES` relationship represents an adverse reaction reported in product labeling. It does not establish definitive clinical causality.

### 4.3 Graph Design

Entities are represented as separate nodes when they have independent meaning, can be shared by multiple records, or participate in graph queries.

Descriptive information is stored as node properties when it does not require an independent relationship.

Stable identifiers are generated by normalizing entity names.

Example identifier formats:

- `drug:ibuprofen:manufacturer_name`
- `manufacturer:manufacturer_name`
- `disease:rheumatoid_arthritis`
- `sideeffect:nausea`

FDA label identifiers are retained as provenance information.

### 4.4 Graph Statistics

The Task 1 graph contains:

**Nodes**

| Node Type | Count |
|---|---:|
| Drug | 237 |
| Manufacturer | 136 |
| Disease | 7 |
| SideEffect | 14 |
| **Total** | **394** |

**Relationships**

| Relationship | Count |
|---|---:|
| MANUFACTURED_BY | 300 |
| TREATS | 9 |
| CAUSES | 15 |
| **Total** | **324** |

### 4.5 Manual Annotation and Verification

A total of 24 relationships were manually annotated from three FDA label records.

| Relationship | Count |
|---|---:|
| TREATS | 9 |
| CAUSES | 15 |
| **Total** | **24** |

The annotation verification results were:

| Check | Result |
|---|---:|
| Confirmed annotations | 24 |
| Unconfirmed annotations | 0 |
| Missing reviewer notes | 0 |
| Review completion | 100% |

These annotations were checked against their corresponding source label text.

### 4.6 Graph Validation

The graph validation process checks:

- Node type validity.
- Stable identifier presence.
- Source label identifier presence.
- Relationship endpoint validity.
- Relationship provenance.
- Exact duplicate relationships.
- Isolated nodes.
- Graph statistics.

The reported validation results are:

| Check | Result |
|---|---:|
| Total nodes | 394 |
| Total edges | 324 |
| Exact duplicate relationships | 0 |
| Isolated nodes | 0 |
| Errors | 0 |
| Warnings | 0 |

**Validation status: PASSED**

The validation report is saved in:

`output/graph_validation_report.txt`

### 4.7 Reproducibility

The graph construction process initializes a new `MultiDiGraph` for each build.

The rebuild consistency test compares SHA-256 hashes of the exported GraphML and JSON files.

Both output files were identical after rebuilding with the same input data.

---

## 5. Task 2 – Relationship Extraction

### 5.1 Extraction Categories

| Relationship | Description |
|---|---|
| `TREATS` | A drug is associated with a therapeutic indication. |
| `CAUSES` | A drug is associated with a reported adverse reaction. |
| `INTERACTS_WITH` | A drug is associated with an interaction involving another drug or substance. |

### 5.2 Rule-Based Extraction

The rule-based method uses predefined linguistic patterns and extraction rules to identify candidate relationships in drug label passages.

The latest candidate dataset used by the query backend is:

`data/processed/task2_rule_based_candidates_v11.json`

The candidates retain relationship types, targets, evidence information, and review statuses.

### 5.3 LLM-Based Extraction

The second approach uses Qwen 3.5 4B through Ollama.

The model receives drug label passages and attempts to identify relevant entities and relationships.

The extraction process stores both accepted candidates and raw model responses.

The main output files are:

- `data/processed/task2_llm_candidates_qwen35_4b.json`
- `data/processed/task2_llm_raw_responses_qwen35_4b.json`

### 5.4 Evidence Tracking and Review Status

Extracted candidate relationships are associated with their original evidence passages.

Evidence tracking supports:

- Identification of the source passage.
- Inspection of candidate relationship records.
- Review of extraction results.
- Traceability of extracted information.

Candidate review statuses include `PENDING` and `MANUAL_REVIEW`.

These statuses indicate that the extracted information requires further review and should not automatically be interpreted as verified medical facts.

---

## 6. Evaluation Methodology

### 6.1 Evaluation Dataset

A manually annotated, model-assisted evaluation dataset was prepared using 50 passages.

The annotation file contains 138 annotation rows across 50 unique passages:

| Passage status | Number of passages |
|---|---:|
| ANNOTATED | 31 |
| NO_RELATION | 13 |
| UNCERTAIN | 6 |
| **Total** | **50** |

Uncertain passages are excluded from Precision, Recall, and F1 calculations.

The annotations are model-assisted/manual and require independent expert validation.

### 6.2 Evaluation Metrics

**Precision**

Precision measures the proportion of predicted relationships that match the gold annotations.

`Precision = TP / (TP + FP)`

**Recall**

Recall measures the proportion of gold relationships successfully identified.

`Recall = TP / (TP + FN)`

**F1-score**

F1-score is the harmonic mean of Precision and Recall.

`F1 = 2 × (Precision × Recall) / (Precision + Recall)`

Where:

- TP: True Positive
- FP: False Positive
- FN: False Negative

### 6.3 Fair Comparison

The LLM successfully processed 17 of the 50 evaluation passages.

Therefore, both methods were evaluated on the same 17 successfully processed passages.

Four uncertain passages were excluded, leaving 13 eligible passages.

The common evaluation subset contained 13 gold positive triples.

Failed LLM generations were not treated as empty predictions. Technical coverage was reported separately from extraction quality.

---

## 7. Experimental Results

### 7.1 Rule-Based and LLM-Based Comparison

| Metric | Rule-Based v11 | Qwen 3.5 4B |
|---|---:|---:|
| True Positives | 4 | 11 |
| False Positives | 0 | 1 |
| False Negatives | 9 | 2 |
| Precision | 1.0000 | 0.9167 |
| Recall | 0.3077 | 0.8462 |
| **F1-score** | **0.4706** | **0.8800** |

The rule-based method achieved perfect precision on the evaluated subset but identified only a limited proportion of the gold relationships.

The LLM-based method achieved higher recall and a higher F1-score. It identified 11 of the 13 gold positive triples, with one false positive and two false negatives.

These results indicate stronger extraction performance for the LLM on the successfully processed evaluation passages.

### 7.2 LLM Technical Coverage

| Metric | Value |
|---|---:|
| Total sample passages | 50 |
| Successful passages | 17 |
| Failed passages | 33 |
| **Technical coverage** | **34%** |

Although Qwen 3.5 4B achieved a higher F1-score, it successfully processed only 34% of the evaluation sample.

Extraction quality on successfully processed passages should not be confused with the reliability of the complete processing pipeline.

### 7.3 Interpretation

The rule-based method is conservative and produced no false positives in the common evaluation subset. However, its recall was limited.

The LLM-based method identified more gold relationships and achieved a higher F1-score. Nevertheless, its technical failure rate was high.

Improvements in output reliability, JSON generation, and error handling are necessary before processing larger datasets.

The evaluation results are exploratory and should not be interpreted as evidence of general performance on all drug labels.

### 7.4 Evaluation Files

The main evaluation artifacts are:

- `data/processed/task2_evaluation_gold_annotations.csv`
- `data/processed/task2_evaluation_passages_50.csv`
- `data/processed/task2_comparison_evaluation_metrics.json`
- `data/processed/task2_comparison_evaluation_details.csv`

---

## 8. Interactive Query System

The web application provides five research queries for exploring drug relationships and supporting evidence.

### Q1 – What conditions are treated by a specific drug?

Example input: `Ibuprofen`

Observed result:

- 4 unique treatment relationships.
- 51 treatment evidence records.

### Q2 – Which drugs are associated with a specific disease?

Example input: `Rheumatoid arthritis`

Observed result:

- 5 unique treatment relationships.
- Results include Ibuprofen, Naproxen, Diclofenac, Diclofenac + Misoprostol, and Esomeprazole + Naproxen.

The displayed evidence counts are associated with the extracted treatment relationships.

### Q3 – What adverse effects are associated with drugs used for a specific disease?

Example input: `Rheumatoid arthritis`

Observed result:

- 5 unique treatment relationships.
- 78 treatment evidence records.
- 93 unique adverse effects.
- 1,828 adverse-effect evidence records.

Examples include nausea, epigastric pain, heartburn, and diarrhea.

### Q4 – What interaction relationships exist between two selected drugs?

Example inputs:

- First drug: `Naproxen`
- Second drug: `Aspirin`

Observed result:

- 2 unique interaction relationships.
- 159 interaction evidence records.

The result includes the Naproxen–Aspirin relationship and an additional relationship involving Esomeprazole + Naproxen and Aspirin.

### Q5 – What adverse effects are commonly reported for two interacting drugs?

Example inputs:

- First drug: `Naproxen`
- Second drug: `Aspirin`

Observed result:

- 2 unique interaction relationships.
- 10 common adverse-effect candidates.

Examples include abdominal pain, diarrhea, dizziness, dyspepsia, edema, and headache.

The interface provides evidence details for the common-effect records.

**Important:** Common reported adverse effects do not establish that a drug interaction caused those effects. These results are exploratory candidates, not clinical conclusions.

---

## 9. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Data processing and backend logic |
| NetworkX | Knowledge graph construction and querying |
| Pandas | Tabular data processing |
| Requests | API communication |
| Matplotlib | Graph visualization |
| FastAPI | Backend API |
| Angular | Interactive frontend |
| Ollama | Local LLM execution |
| Qwen 3.5 4B | LLM-based relationship extraction |
| JSON | Data and candidate storage |
| CSV | Annotation and evaluation datasets |
| GraphML | Graph serialization |
| openFDA API | Drug label data source |

---

## 10. Project Structure

The following structure shows the main project components and important output files. Some intermediate scripts and supporting files are omitted for readability.

```text
DrugSafetyKnowledgeGraph/
│
├── data/
│   ├── raw/
│   └── processed/
│       ├── openfda_nsaid_labels_300.json
│       ├── manual_annotations.csv
│       ├── task2_passages.json
│       ├── task2_rule_based_candidates_v11.json
│       ├── task2_llm_candidates_qwen35_4b.json
│       ├── task2_llm_raw_responses_qwen35_4b.json
│       ├── task2_evaluation_gold_annotations.csv
│       ├── task2_evaluation_passages_50.csv
│       ├── task2_comparison_evaluation_metrics.json
│       └── task2_comparison_evaluation_details.csv
│
├── output/
│   ├── drug_safety_knowledge_graph.graphml
│   ├── drug_safety_knowledge_graph.json
│   ├── graph_validation_report.txt
│   ├── query_results.json
│   └── rheumatoid_arthritis_graph.png
│
├── src/
│   ├── build_knowledge_graph.py
│   ├── validate_graph.py
│   ├── query_knowledge_graph.py
│   └── other data preparation and extraction scripts
│
├── web/
│   ├── backend/
│   │   ├── query_engine.py
│   │   └── other backend application files
│   │
│   └── frontend/
│       └── src/
│           └── app/
│               ├── app.ts
│               ├── app.html
│               └── app.css
│
├── report/
│   ├── Drug_Safety_Knowledge_Graph_Report.docx
│   ├── code/
│   └── data/
│
├── requirements.txt
└── README.md
```

---

## 11. Limitations

The project has several limitations:

1. The evaluation sample contains only 50 passages and is not sufficient to establish general performance.
2. The LLM successfully processed only 17 of the 50 evaluation passages.
3. Gold annotations are model-assisted/manual and have not undergone independent expert validation.
4. Entity resolution accuracy has not been evaluated separately.
5. The rule-based and LLM-based methods may produce different levels of detail in their target expressions.
6. Some candidate relationships remain PENDING or require MANUAL_REVIEW.
7. Extracted relationships reflect information in drug labeling text and should not be interpreted as independently verified causal or clinical relationships.
8. Task 2 candidate data is loaded separately from the Task 1 GraphML file.
9. The prototype is not designed to provide medical recommendations or clinical decision support.

---

## 12. Conclusion

This project developed a Drug Safety Knowledge Graph prototype using structured openFDA metadata and textual drug label information.

Task 1 established a structured graph representation, while Task 2 explored the extraction of therapeutic indications, adverse reactions, and drug interactions using rule-based and LLM-based approaches.

On the common eligible evaluation subset, Qwen 3.5 4B achieved an F1-score of 0.88, compared with 0.4706 for the rule-based method. The LLM-based approach demonstrated stronger recall, although its technical coverage was limited to 34% of the original evaluation sample.

The interactive query system provides five research questions and allows users to inspect extracted relationships and their supporting evidence.

Overall, the project demonstrates the potential of combining knowledge graphs, rule-based information extraction, and LLM-based extraction for drug safety information exploration.

---

## 13. Future Work

Potential future improvements include:

- Improving LLM output validation and error recovery.
- Increasing technical coverage across the full passage dataset.
- Conducting independent expert annotation and validation.
- Improving entity normalization and resolution.
- Expanding the evaluation dataset.
- Adding confidence and provenance information to extracted relationships.
- Exploring the integration of validated Task 2 relationships directly into a unified graph representation.
- Improving the web interface and evidence exploration capabilities.

---

## 14. References

1. U.S. Food and Drug Administration. **openFDA Drug Label API**. https://open.fda.gov/apis/drug/label/
2. NetworkX Developers. **NetworkX Documentation**. https://networkx.org/documentation/stable/
3. FastAPI. **FastAPI Documentation**. https://fastapi.tiangolo.com/
4. Angular. **Angular Documentation**. https://angular.dev/
5. Ollama. **Ollama Documentation**. https://docs.ollama.com/

Additional references for the Qwen model, information extraction methods, and knowledge graph methodology should be added according to the final academic bibliography.

---

## 15. Research Prototype Disclaimer

This application is intended solely for academic research and information exploration.

The extracted relationships are based on drug label information and automated or manually prepared annotations. They may contain extraction errors, incomplete information, or unresolved entity references.

The application must not be used to make medical decisions, diagnose conditions, recommend treatments, or replace advice from qualified healthcare professionals.


## Run
Backend : 
.\.venv\Scripts\Activate.ps1
cd web\backend
uvicorn main:app --reload --host 127.0.0.1 --port 8000

Frontend : 

cd web\frontend
npm start

npx ng serve

