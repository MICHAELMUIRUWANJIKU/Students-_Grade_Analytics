import axios from "axios";

// In dev, Vite proxies /api -> http://localhost:8000 (see vite.config.js).
// In production, set VITE_API_BASE_URL at build time (e.g. in a .env file
// or your deployment platform's env vars) to point at the deployed API.
const baseURL = import.meta.env.VITE_API_BASE_URL || "";

const client = axios.create({ baseURL });

export async function uploadDataset(file) {
  const form = new FormData();
  form.append("file", file);
  const { data } = await client.post("/api/datasets", form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}

export async function getAnalysis(datasetId) {
  const { data } = await client.get(`/api/datasets/${datasetId}/analysis`);
  return data;
}

export function htmlReportUrl(datasetId) {
  return `${baseURL}/api/datasets/${datasetId}/report.html`;
}

export function deidentifiedExportUrl(datasetId) {
  return `${baseURL}/api/datasets/${datasetId}/export/deidentified.csv`;
}

export async function deleteDataset(datasetId) {
  await client.delete(`/api/datasets/${datasetId}`);
}
