
import { Component, signal, computed } from '@angular/core';
import { FormsModule } from '@angular/forms';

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

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [FormsModule],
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
}
