

import {
  Component,
  signal,
  computed,
  ElementRef,
  ViewChild,
  AfterViewInit,
  OnDestroy
} from '@angular/core';

import { FormsModule } from '@angular/forms';
import {CommonModule, JsonPipe, NgClass} from '@angular/common';
import { KeyValuePipe } from '@angular/common';
import cytoscape, {
  Core,
  ElementDefinition
} from 'cytoscape';

interface Candidate {
  candidate_id?: string;
  subject?: string;
  object?: string;
  relation?: string;
  review_status?: string;
  evidence?: string;
  normalization_status?: string;
  evidence_context_status?: string;
  [key: string]: any;
}

type QueryMode =
  | 'drug'
  | 'disease'
  | 'manufacturer'
  | 'interactions'
  | 'top'
  | 'review'
  | 'evidence'
  | 'shared-diseases';

type ResearchQuestion = 'Q1' | 'Q2' | 'Q3' | 'Q4' | 'Q5';

type GraphRelation =
  | 'ALL'
  | 'TREATS'
  | 'CAUSES'
  | 'INTERACTS_WITH';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [FormsModule, JsonPipe, NgClass,CommonModule,KeyValuePipe],
  templateUrl: './app.html',
  styleUrl: './app.css'
})
export class App implements AfterViewInit, OnDestroy {

  private readonly apiUrl = 'http://127.0.0.1:8000/api';

  // =====================================================
  // CANDIDATE RECORDS
  // =====================================================

  candidates = signal<Candidate[]>([]);
  loading = signal(true);
  error = signal('');

  searchTerm = signal('');
  selectedRelation = signal('ALL');
  selectedStatus = signal('ALL');

  normalizationMetadata = signal<any>({});

  filteredCandidates = computed(() => {
    const term = this.searchTerm().toLowerCase().trim();

    return this.candidates().filter(item => {

      const matchesSearch =
        !term ||
        `${item.subject ?? ''} ${item.object ?? ''} ${item.evidence ?? ''}`
          .toLowerCase()
          .includes(term);

      const matchesRelation =
        this.selectedRelation() === 'ALL' ||
        item.relation === this.selectedRelation();

      const matchesStatus =
        this.selectedStatus() === 'ALL' ||
        item.review_status === this.selectedStatus();

      return matchesSearch && matchesRelation && matchesStatus;
    });
  });

  totalCandidates = computed(() => this.candidates().length);

  treatsCount = computed(() =>
    this.candidates().filter(x => x.relation === 'TREATS').length
  );

  causesCount = computed(() =>
    this.candidates().filter(x => x.relation === 'CAUSES').length
  );

  interactionsCount = computed(() =>
    this.candidates().filter(x => x.relation === 'INTERACTS_WITH').length
  );

  pendingCount = computed(() =>
    this.candidates().filter(x => x.review_status === 'PENDING').length
  );

  manualReviewCount = computed(() =>
    this.candidates().filter(x => x.review_status === 'MANUAL_REVIEW').length
  );

  // =====================================================
  // RESEARCH QUESTIONS
  // =====================================================

  activeResearchQuestion = signal<ResearchQuestion | null>(null);
  researchLoading = signal(false);
  researchError = signal('');
  researchResult = signal<any>(null);

  researchDrugA = signal('Naproxen');
  researchDrugB = signal('Warfarin');
  researchDisease = signal('rheumatoid arthritis');

  // =====================================================
  // ADVANCED QUERY EXPLORER
  // =====================================================

  queryMode = signal<QueryMode>('drug');

  queryInput = signal('');
  queryInput2 = signal('');
  candidateId = signal('');

  queryRelation = signal('CAUSES');
  queryReviewStatus = signal('PENDING');
  queryLimit = signal(10);

  queryLoading = signal(false);
  queryError = signal('');
  queryResult = signal<any>(null);

  // =====================================================
  // KNOWLEDGE GRAPH EXPLORER
  // =====================================================

  @ViewChild('knowledgeGraph')
  graphContainer?: ElementRef<HTMLDivElement>;

  private graph: Core | null = null;

  graphSearchTerm = signal('');
  graphRelationFilter = signal<GraphRelation>('ALL');

  graphNodeCount = signal(0);
  graphEdgeCount = signal(0);

  graphError = signal('');

  selectedGraphNode = signal<any>(null);

  // =====================================================
  // INITIALIZATION
  // =====================================================

  constructor() {
    this.loadData();
  }

  ngAfterViewInit(): void {
    this.renderKnowledgeGraph();
  }

  ngOnDestroy(): void {
    this.destroyGraph();
  }

  // =====================================================
  // LOAD CANDIDATE DATA
  // =====================================================

  async loadData(): Promise<void> {

    this.loading.set(true);
    this.error.set('');

    try {

      const normalizationResponse =
        await fetch(`${this.apiUrl}/normalization`);

      if (normalizationResponse.ok) {

        const normalization =
          await normalizationResponse.json();

        this.normalizationMetadata.set(
          normalization.metadata ?? {}
        );
      }

      const firstResponse = await fetch(
        `${this.apiUrl}/candidates?limit=1000&offset=0`
      );

      if (!firstResponse.ok) {
        throw new Error('Candidate API request failed.');
      }

      const firstPage = await firstResponse.json();

      const allRecords: Candidate[] = [
        ...(firstPage.results ?? [])
      ];

      const total = firstPage.total ?? allRecords.length;

      for (let offset = 1000; offset < total; offset += 1000) {

        const response = await fetch(
          `${this.apiUrl}/candidates?limit=1000&offset=${offset}`
        );

        if (!response.ok) {
          throw new Error('Could not load all candidate records.');
        }

        const page = await response.json();

        allRecords.push(...(page.results ?? []));
      }

      this.candidates.set(allRecords);

      if (allRecords.length === 0) {
        this.error.set(
          'No candidate records were returned by the API.'
        );
      }

      this.renderKnowledgeGraph();

    } catch (err) {

      console.error(err);

      this.error.set(
        'Backend connection failed. Make sure FastAPI is running.'
      );

    } finally {

      this.loading.set(false);
    }
  }

  // =====================================================
  // RESEARCH QUESTION EXECUTION
  // =====================================================

  async runResearchQuestion(
    question: ResearchQuestion
  ): Promise<void> {

    this.activeResearchQuestion.set(question);

    this.researchLoading.set(true);
    this.researchError.set('');
    this.researchResult.set(null);

    try {

      let url = '';

      switch (question) {

        case 'Q1':
          url = `${this.apiUrl}/query/research/q1`;
          break;

        case 'Q2':
          url = `${this.apiUrl}/query/research/q2`;
          break;

        case 'Q3':
          url =
            `${this.apiUrl}/query/research/q3?disease_name=${encodeURIComponent(
              this.researchDisease()
            )}`;
          break;

        case 'Q4':
          url =
            `${this.apiUrl}/query/research/q4?drug_a=${encodeURIComponent(
              this.researchDrugA()
            )}&drug_b=${encodeURIComponent(
              this.researchDrugB()
            )}`;
          break;

        case 'Q5':
          url =
            `${this.apiUrl}/query/research/q5?drug_a=${encodeURIComponent(
              this.researchDrugA()
            )}&drug_b=${encodeURIComponent(
              this.researchDrugB()
            )}`;
          break;
      }

      const response = await fetch(url);

      if (!response.ok) {
        throw new Error(
          `API request failed: HTTP ${response.status}`
        );
      }

      const data = await response.json();

      this.researchResult.set(data);

      this.renderKnowledgeGraph();

    } catch (err) {

      console.error(err);

      this.researchError.set(
        err instanceof Error
          ? err.message
          : 'Research query failed.'
      );

    } finally {

      this.researchLoading.set(false);
    }
  }

  // =====================================================
  // ADVANCED QUERY EXECUTION
  // =====================================================

  async runQuery(): Promise<void> {

    this.queryLoading.set(true);
    this.queryError.set('');
    this.queryResult.set(null);

    try {

      let url = '';

      const first = encodeURIComponent(
        this.queryInput().trim()
      );

      const second = encodeURIComponent(
        this.queryInput2().trim()
      );

      switch (this.queryMode()) {

        case 'drug':

          if (!first) {
            throw new Error('Enter a drug name.');
          }

          url = `${this.apiUrl}/query/drug/${first}`;
          break;

        case 'disease':

          if (!first) {
            throw new Error('Enter a disease name.');
          }

          url = `${this.apiUrl}/query/disease/${first}`;
          break;

        case 'manufacturer':

          if (!first) {
            throw new Error('Enter a manufacturer name.');
          }

          url = `${this.apiUrl}/query/manufacturer/${first}`;
          break;

        case 'interactions':

          if (!first || !second) {
            throw new Error('Enter both drug names.');
          }

          url =
            `${this.apiUrl}/query/interactions?drug_a=${first}&drug_b=${second}`;

          break;

        case 'top':

          url =
            `${this.apiUrl}/query/top?relation=${this.queryRelation()}&limit=${this.queryLimit()}`;

          break;

        case 'review':

          url =
            `${this.apiUrl}/query/review?review_status=${this.queryReviewStatus()}&limit=${this.queryLimit()}`;

          break;

        case 'evidence':

          if (!this.candidateId().trim()) {
            throw new Error('Enter a candidate ID.');
          }

          url =
            `${this.apiUrl}/query/evidence/${encodeURIComponent(
              this.candidateId().trim()
            )}`;

          break;

        case 'shared-diseases':

          if (!first || !second) {
            throw new Error('Enter both drug names.');
          }

          url =
            `${this.apiUrl}/query/shared-diseases?drug_a=${first}&drug_b=${second}`;

          break;
      }

      const response = await fetch(url);

      if (!response.ok) {
        throw new Error(
          `API request failed: HTTP ${response.status}`
        );
      }

      const data = await response.json();

      this.queryResult.set(data);

      this.renderKnowledgeGraph();

    } catch (err) {

      console.error(err);

      this.queryError.set(
        err instanceof Error
          ? err.message
          : 'Query failed.'
      );

    } finally {

      this.queryLoading.set(false);
    }
  }

  resetQuery(): void {

    this.queryInput.set('');
    this.queryInput2.set('');
    this.candidateId.set('');

    this.queryResult.set(null);
    this.queryError.set('');
  }

  // =====================================================
  // KNOWLEDGE GRAPH: BUILD GRAPH DATA
  // =====================================================

  private buildGraphElements(): ElementDefinition[] {

    const nodes = new Map<string, ElementDefinition>();
    const edges = new Map<string, ElementDefinition>();

    const addNode = (
      name: string,
      type: string
    ): string => {

      const cleanName = String(name ?? '').trim();

      if (!cleanName) {
        return '';
      }

      const normalizedType = type.toLowerCase();

      const id =
        `${normalizedType}_${cleanName.toLowerCase()}`
          .replace(/[^a-z0-9_-]/g, '_');

      if (!nodes.has(id)) {

        nodes.set(id, {
          group: 'nodes',
          data: {
            id,
            label: cleanName,
            type: normalizedType
          }
        });
      }

      return id;
    };

    const addEdge = (
      sourceName: string,
      targetName: string,
      relation: string,
      candidate?: Candidate
    ): void => {

      const normalizedRelation =
        String(relation ?? '').toUpperCase();

      if (
        !['TREATS', 'CAUSES', 'INTERACTS_WITH'].includes(
          normalizedRelation
        )
      ) {
        return;
      }

      let sourceType = 'drug';
      let targetType = 'entity';

      if (normalizedRelation === 'TREATS') {
        targetType = 'disease';
      }

      if (normalizedRelation === 'CAUSES') {
        targetType = 'adverse_effect';
      }

      if (normalizedRelation === 'INTERACTS_WITH') {
        targetType = 'drug';
      }

      const source = addNode(sourceName, sourceType);
      const target = addNode(targetName, targetType);

      if (!source || !target || source === target) {
        return;
      }

      const edgeId =
        `${source}_${normalizedRelation}_${target}`;

      const existing = edges.get(edgeId);

      if (existing) {

        const data = existing.data as any;

        data.evidenceCount =
          (data.evidenceCount ?? 1) + 1;

        if (candidate?.candidate_id) {
          data.candidateIds.push(candidate.candidate_id);
        }

        return;
      }

      edges.set(edgeId, {
        group: 'edges',
        data: {
          id: edgeId,
          source,
          target,
          relation: normalizedRelation,
          evidenceCount: 1,
          candidateIds: candidate?.candidate_id
            ? [candidate.candidate_id]
            : [],
          reviewStatus: candidate?.review_status ?? ''
        }
      });
    };

    // Add relationships from candidate records.

    const candidateRecords = this.candidates();

    candidateRecords.forEach(candidate => {

      const subject = candidate.subject;
      const object = candidate.object;
      const relation = candidate.relation;

      if (subject && object && relation) {
        addEdge(
          subject,
          object,
          relation,
          candidate
        );
      }
    });

    // Read relationship records from research/query results.

    const visited = new WeakSet<object>();

    const scanData = (
      value: any,
      depth = 0
    ): void => {

      if (
        value === null ||
        value === undefined ||
        depth > 8
      ) {
        return;
      }

      if (typeof value !== 'object') {
        return;
      }

      if (visited.has(value)) {
        return;
      }

      visited.add(value);

      if (Array.isArray(value)) {

        value.forEach(item => {
          scanData(item, depth + 1);
        });

        return;
      }

      const subject =
        value.subject ??
        value.drug_name ??
        value.drug_a;

      const object =
        value.object ??
        value.target ??
        value.drug_b;

      const relation =
        value.relation ??
        value.relationship;

      if (
        typeof subject === 'string' &&
        typeof object === 'string' &&
        typeof relation === 'string'
      ) {

        addEdge(
          subject,
          object,
          relation,
          value as Candidate
        );
      }

      if (Array.isArray(value.matched_drugs)) {

        value.matched_drugs.forEach((drug: any) => {

          const name =
            drug.name ??
            drug.drug_name ??
            drug.label;

          if (name) {
            addNode(name, 'drug');
          }
        });
      }

      Object.values(value).forEach(child => {
        scanData(child, depth + 1);
      });
    };

    scanData(this.researchResult());
    scanData(this.queryResult());

    return [
      ...Array.from(nodes.values()),
      ...Array.from(edges.values())
    ];
  }

  // =====================================================
  // KNOWLEDGE GRAPH: RENDER
  // =====================================================

  renderKnowledgeGraph(): void {

    const container = this.graphContainer?.nativeElement;

    if (!container) {
      return;
    }

    const elements = this.buildGraphElements();

    const allNodes = elements.filter(
      element => element.group === 'nodes'
    );

    const allEdges = elements.filter(
      element => element.group === 'edges'
    );

    const selectedRelation = this.graphRelationFilter();

    const filteredEdges = allEdges.filter(edge => {

      if (selectedRelation === 'ALL') {
        return true;
      }

      return (
        (edge.data as any).relation === selectedRelation
      );
    });

    const searchTerm =
      this.graphSearchTerm().trim().toLowerCase();

    // Collect all nodes connected by the active relationships.

    const connectedNodeIds = new Set<string>();

    filteredEdges.forEach(edge => {

      const data = edge.data as any;

      connectedNodeIds.add(data.source);
      connectedNodeIds.add(data.target);
    });

    // Find matching nodes.

    const matchingNodeIds = new Set<string>();

    if (searchTerm) {

      allNodes.forEach(node => {

        const data = node.data as any;

        if (
          String(data.label)
            .toLowerCase()
            .includes(searchTerm)
        ) {
          matchingNodeIds.add(data.id);
        }
      });
    }

    // Show matching nodes and their direct neighbors.

    const visibleNodeIds = new Set<string>();

    if (!searchTerm) {

      connectedNodeIds.forEach(id => {
        visibleNodeIds.add(id);
      });

    } else {

      matchingNodeIds.forEach(id => {
        visibleNodeIds.add(id);
      });

      filteredEdges.forEach(edge => {

        const data = edge.data as any;

        if (matchingNodeIds.has(data.source)) {
          visibleNodeIds.add(data.target);
        }

        if (matchingNodeIds.has(data.target)) {
          visibleNodeIds.add(data.source);
        }
      });
    }

    const visibleNodes = allNodes.filter(node => {

      const id = (node.data as any).id;

      return visibleNodeIds.has(id);
    });

    const visibleEdges = filteredEdges.filter(edge => {

      const data = edge.data as any;

      return (
        visibleNodeIds.has(data.source) &&
        visibleNodeIds.has(data.target)
      );
    });

    const visibleElements = [
      ...visibleNodes,
      ...visibleEdges
    ];

    this.graphNodeCount.set(visibleNodes.length);
    this.graphEdgeCount.set(visibleEdges.length);
    this.graphError.set('');

    this.destroyGraph();

    if (visibleNodes.length === 0) {

      this.graphError.set(
        searchTerm
          ? `No matching graph node found for "${searchTerm}".`
          : 'No graph relationships found. Run a query or load candidate records.'
      );

      return;
    }

    this.graph = cytoscape({

      container,

      elements: visibleElements,

      layout: {
        name: 'cose',
        animate: true,
        animationDuration: 500,
        nodeRepulsion: 8000,
        idealEdgeLength: 120,
        edgeElasticity: 100,
        gravity: 0.25,
        padding: 40
      },

      style: [

        {
          selector: 'node',
          style: {
            'background-color': '#0f766e',
            'label': 'data(label)',
            'color': '#ffffff',
            'font-size': 11,
            'font-weight': 600,
            'text-wrap': 'wrap',
            'text-max-width': '110px',
            'text-valign': 'center',
            'text-halign': 'center',
            'width': 58,
            'height': 58,
            'border-width': 2,
            'border-color': '#ccfbf1'
          }
        },

        {
          selector: 'node[type = "drug"]',
          style: {
            'background-color': '#0f766e',
            'shape': 'round-rectangle'
          }
        },

        {
          selector: 'node[type = "disease"]',
          style: {
            'background-color': '#2563eb',
            'shape': 'ellipse'
          }
        },

        {
          selector: 'node[type = "adverse_effect"]',
          style: {
            'background-color': '#d97706',
            'shape': 'diamond'
          }
        },

        {
          selector: 'node[type = "entity"]',
          style: {
            'background-color': '#64748b',
            'shape': 'ellipse'
          }
        },

        {
          selector: 'edge',
          style: {
            'width': 2,
            'line-color': '#94a3b8',
            'target-arrow-color': '#94a3b8',
            'target-arrow-shape': 'triangle',
            'curve-style': 'bezier',
            'label': 'data(relation)',
            'font-size': 9,
            'color': '#475569',
            'text-background-color': '#ffffff',
            'text-background-opacity': 0.9,
            'text-background-padding': '3px'
          }
        },

        {
          selector: 'edge[relation = "TREATS"]',
          style: {
            'line-color': '#2563eb',
            'target-arrow-color': '#2563eb'
          }
        },

        {
          selector: 'edge[relation = "CAUSES"]',
          style: {
            'line-color': '#d97706',
            'target-arrow-color': '#d97706'
          }
        },

        {
          selector: 'edge[relation = "INTERACTS_WITH"]',
          style: {
            'line-color': '#dc2626',
            'target-arrow-color': '#dc2626'
          }
        },

        {
          selector: 'node:selected',
          style: {
            'border-width': 5,
            'border-color': '#14b8a6'
          }
        }
      ],

      minZoom: 0.2,
      maxZoom: 3,
      wheelSensitivity: 0.2
    });

    // Node click: show node details.

    this.graph.on('tap', 'node', event => {

      const nodeData = event.target.data();

      this.selectedGraphNode.set(nodeData);
    });

    // Background click: clear selection.

    this.graph.on('tap', event => {

      if (event.target === this.graph) {
        this.selectedGraphNode.set(null);
      }
    });
  }

  // =====================================================
  // KNOWLEDGE GRAPH: FILTERS AND CONTROLS
  // =====================================================

  updateGraph(): void {
    this.renderKnowledgeGraph();
  }

  searchGraph(): void {
    this.renderKnowledgeGraph();
  }

  resetGraph(): void {

    this.graphSearchTerm.set('');
    this.graphRelationFilter.set('ALL');
    this.selectedGraphNode.set(null);

    this.renderKnowledgeGraph();
  }

  fitGraph(): void {

    if (this.graph) {
      this.graph.fit(undefined, 40);
    }
  }

  zoomIn(): void {

    if (this.graph) {

      this.graph.zoom({
        level: this.graph.zoom() * 1.2,
        renderedPosition: {
          x: this.graph.width() / 2,
          y: this.graph.height() / 2
        }
      });
    }
  }

  zoomOut(): void {

    if (this.graph) {

      this.graph.zoom({
        level: this.graph.zoom() / 1.2,
        renderedPosition: {
          x: this.graph.width() / 2,
          y: this.graph.height() / 2
        }
      });
    }
  }

  private destroyGraph(): void {

    if (this.graph) {
      this.graph.destroy();
      this.graph = null;
    }
  }
}
