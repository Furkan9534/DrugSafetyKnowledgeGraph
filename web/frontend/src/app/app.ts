
import { Component, signal, computed } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { JsonPipe } from '@angular/common';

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
@Component({
  selector: 'app-root',
  standalone: true,
  imports: [FormsModule, JsonPipe],
  templateUrl: './app.html',
  styleUrl: './app.css'
})
export class App {
  private readonly apiUrl = 'http://127.0.0.1:8000/api';

  candidates = signal<Candidate[]>([]);
  loading = signal(true);
  error = signal('');
  searchTerm = signal('');
  selectedRelation = signal('ALL');
  selectedStatus = signal('ALL');
  normalizationMetadata = signal<any>({});

// Research Questions
activeResearchQuestion = signal<ResearchQuestion | null>(null);
researchLoading = signal(false);
researchError = signal('');
researchResult = signal<any>(null);

researchDrugA = signal('Naproxen');
researchDrugB = signal('Warfarin');
researchDisease = signal('rheumatoid arthritis');

  // Knowledge Graph Explorer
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

  filteredCandidates = computed(() => {
    const term = this.searchTerm().toLowerCase().trim();

    return this.candidates().filter(item => {
      const matchesSearch = !term ||
        `${item.subject ?? ''} ${item.object ?? ''} ${item.evidence ?? ''}`
          .toLowerCase().includes(term);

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

  constructor() {
    this.loadData();
  }

  async loadData() {
    this.loading.set(true);
    this.error.set('');

    try {
      const normalizationResponse = await fetch(
        `${this.apiUrl}/normalization`
      );

      if (normalizationResponse.ok) {
        const normalization = await normalizationResponse.json();
        this.normalizationMetadata.set(normalization.metadata ?? {});
      }

      const firstResponse = await fetch(
        `${this.apiUrl}/candidates?limit=1000&offset=0`
      );

      if (!firstResponse.ok) {
        throw new Error('Candidate API request failed.');
      }

      const firstPage = await firstResponse.json();
      const allRecords: Candidate[] = [...(firstPage.results ?? [])];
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
        this.error.set('No candidate records were returned by the API.');
      }

    } catch (err) {
      console.error(err);
      this.error.set(
        'Backend connection failed. Make sure FastAPI is running.'
      );
    } finally {
      this.loading.set(false);
    }
  }

async runResearchQuestion(question: ResearchQuestion) {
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
        url = `${this.apiUrl}/query/research/q3?disease_name=${encodeURIComponent(this.researchDisease())}`;
        break;

      case 'Q4':
        url = `${this.apiUrl}/query/research/q4?drug_a=${encodeURIComponent(this.researchDrugA())}&drug_b=${encodeURIComponent(this.researchDrugB())}`;
        break;

      case 'Q5':
        url = `${this.apiUrl}/query/research/q5?drug_a=${encodeURIComponent(this.researchDrugA())}&drug_b=${encodeURIComponent(this.researchDrugB())}`;
        break;
    }

    const response = await fetch(url);

    if (!response.ok) {
      throw new Error(`API request failed: HTTP ${response.status}`);
    }

    const data = await response.json();
    this.researchResult.set(data);

  } catch (err) {
    console.error(err);
    this.researchError.set(
      err instanceof Error ? err.message : 'Research query failed.'
    );
  } finally {
    this.researchLoading.set(false);
  }
}

  async runQuery() {
    this.queryLoading.set(true);
    this.queryError.set('');
    this.queryResult.set(null);

    try {
      let url = '';

      const first = encodeURIComponent(this.queryInput().trim());
      const second = encodeURIComponent(this.queryInput2().trim());

      switch (this.queryMode()) {
        case 'drug':
          if (!first) throw new Error('Enter a drug name.');
          url = `${this.apiUrl}/query/drug/${first}`;
          break;

        case 'disease':
          if (!first) throw new Error('Enter a disease name.');
          url = `${this.apiUrl}/query/disease/${first}`;
          break;

        case 'manufacturer':
          if (!first) throw new Error('Enter a manufacturer name.');
          url = `${this.apiUrl}/query/manufacturer/${first}`;
          break;

        case 'interactions':
          if (!first || !second) {
            throw new Error('Enter both drug names.');
          }
          url = `${this.apiUrl}/query/interactions?drug_a=${first}&drug_b=${second}`;
          break;

        case 'top':
          url = `${this.apiUrl}/query/top?relation=${this.queryRelation()}&limit=${this.queryLimit()}`;
          break;

        case 'review':
          url = `${this.apiUrl}/query/review?review_status=${this.queryReviewStatus()}&limit=${this.queryLimit()}`;
          break;

        case 'evidence':
          if (!this.candidateId().trim()) {
            throw new Error('Enter a candidate ID.');
          }
          url = `${this.apiUrl}/query/evidence/${encodeURIComponent(this.candidateId().trim())}`;
          break;

        case 'shared-diseases':
          if (!first || !second) {
            throw new Error('Enter both drug names.');
          }
          url = `${this.apiUrl}/query/shared-diseases?drug_a=${first}&drug_b=${second}`;
          break;
      }

      const response = await fetch(url);

      if (!response.ok) {
        throw new Error(`API request failed: HTTP ${response.status}`);
      }

      const data = await response.json();
      this.queryResult.set(data);

    } catch (err) {
      console.error(err);
      this.queryError.set(
        err instanceof Error ? err.message : 'Query failed.'
      );
    } finally {
      this.queryLoading.set(false);
    }
  }

  resetQuery() {
    this.queryInput.set('');
    this.queryInput2.set('');
    this.candidateId.set('');
    this.queryResult.set(null);
    this.queryError.set('');
  }
}
