import { inject, Injectable } from "@angular/core";
import { HttpClient } from "@angular/common/http";
import { environment } from '../../../environments/environment';

@Injectable({
    providedIn: 'root'
})

export class ApiService {
    private http = inject(HttpClient);
    private baseUrl = environment.apiUrl

    analyzeLogs(payload: any) {
    return this.http.post(`${this.baseUrl}/analyze`, payload);
  }
    
}