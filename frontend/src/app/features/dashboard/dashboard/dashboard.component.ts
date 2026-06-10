import { Component, computed, inject, signal } from '@angular/core';
import { ApiService } from '../../../core/services/api.service';
import { WebSocketService } from '../../../core/services/websocket.service';
import { FormsModule } from '@angular/forms';
interface JobState {
  loading: boolean;
  progress: string;
  result: any;
}
@Component({
  selector: 'app-dashboard',
  imports: [FormsModule],
  templateUrl: './dashboard.component.html',
  styleUrl: './dashboard.component.css'
})
export class DashboardComponent {
  ws = inject(WebSocketService);

  log = signal('');
  jobs = signal<Record<string, JobState>>({})
  currentJobId = signal<string | null>(null);
  currentJob = computed(() => {const jobId = this.currentJobId();

  if (!jobId) return null;

  return this.jobs()[jobId];});

  ngOnInit() {
    this.ws.connect();

    this.ws.messages$.subscribe((msg: any) => {
      this.handleSocketMessage(msg);
    });
  }

  analyze() {
    const value = this.log().trim();
    if (!value) return;

    this.ws.send({
      type: 'log',
      service: 'payment',
      level: 'error',
      message: value
    });

    this.log.set('');
  }

  private handleSocketMessage(msg: any) {

    if (msg.event === 'job_started') {
      this.currentJobId.set(msg.job_id);

      this.jobs.update(jobs => ({
        ...jobs,
        [msg.job_id]: {
          loading: true,
          progress: 'Starting analysis...',
          result: null
        }
      }));

      return;
    }
    // Ignore unknown jobs
    if (!msg.job_id || msg.job_id !== this.currentJobId()) {
      return;
    }
    if (msg.event === 'progress') {
      this.updateProgress(msg);
    }

    if (msg.event === 'analysis_complete') {
      this.jobs.update(jobs => ({
        ...jobs,
        [msg.job_id]: {
          ...jobs[msg.job_id],
          loading: false,
          progress: 'Completed',
          result: msg
        }
      }));
    }
    if (msg.event === 'analysis_failed') {
      this.jobs.update(jobs => ({
        ...jobs,
        [msg.job_id]: {
          ...jobs[msg.job_id],
          loading: false,
          progress: 'Failed',
          result: null
        }
      }));
      alert(msg.error); 
    }
  }

  private updateProgress(msg: any) {
    let progress = '';

    if (msg.step === 'parse' && msg.status === 'started') {
      progress = 'Parsing logs...';
    }

    if (msg.step === 'root' && msg.status === 'started') {
      progress = 'Finding root cause...';
    }

    if (msg.step === 'fix' && msg.status === 'started') {
      progress = 'Generating fixes...';
    }

    if (msg.step === 'llm_analyser' && msg.status === 'started') {
      progress = 'AI analysing incident...';
    }
    this.jobs.update(jobs => ({
      ...jobs,
      [msg.job_id]: {
        ...jobs[msg.job_id],
        progress
      }
    }));

  }
}

export interface AnalysisResult {
  event: string;
  parsed: any;
  root_cause: any;
  fixes: any;
  step: string;
  status: string;
}