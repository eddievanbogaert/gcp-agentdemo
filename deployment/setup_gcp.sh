#!/usr/bin/env bash
# One-shot bootstrap for the Google Cloud project that will host the agent.
#
# Enables required APIs, creates a Cloud Storage staging bucket, and grants
# the minimum IAM roles required for the agent and its developers. Re-runs
# are safe — every step is idempotent.
#
# Usage:
#   ./deployment/setup_gcp.sh                # uses values from .env
#   PROJECT_ID=foo LOCATION=us-central1 ./deployment/setup_gcp.sh

set -euo pipefail

if [[ -f .env ]]; then
  # shellcheck disable=SC2046
  export $(grep -E '^[A-Z_]+=' .env | grep -v '^#' | xargs -d '\n' -I{} echo {})
fi

PROJECT_ID="${PROJECT_ID:-${GOOGLE_CLOUD_PROJECT:?GOOGLE_CLOUD_PROJECT not set}}"
LOCATION="${LOCATION:-${GOOGLE_CLOUD_LOCATION:-us-central1}}"
BUCKET="${AGENT_STAGING_BUCKET:?AGENT_STAGING_BUCKET not set (e.g. gs://my-bucket)}"
SERVICE_ACCOUNT_EMAIL="${SERVICE_ACCOUNT_EMAIL:-}"

echo ">> Project: ${PROJECT_ID}"
echo ">> Location: ${LOCATION}"
echo ">> Staging bucket: ${BUCKET}"

echo ">> Setting active project"
gcloud config set project "${PROJECT_ID}" >/dev/null

echo ">> Enabling APIs"
gcloud services enable \
  aiplatform.googleapis.com \
  bigquery.googleapis.com \
  cloudbuild.googleapis.com \
  cloudtrace.googleapis.com \
  logging.googleapis.com \
  storage.googleapis.com \
  discoveryengine.googleapis.com \
  --project "${PROJECT_ID}"

echo ">> Ensuring staging bucket exists"
if ! gcloud storage buckets describe "${BUCKET}" >/dev/null 2>&1; then
  gcloud storage buckets create "${BUCKET}" \
    --project "${PROJECT_ID}" \
    --location "${LOCATION}" \
    --uniform-bucket-level-access
fi

# Agent Runtime executes the agent as the AI Platform Reasoning Engine
# service agent. Grant it the roles the agent's tools need.
PROJECT_NUMBER="$(gcloud projects describe "${PROJECT_ID}" --format='value(projectNumber)')"
RUNTIME_SA="service-${PROJECT_NUMBER}@gcp-sa-aiplatform-re.iam.gserviceaccount.com"

echo ">> Granting IAM roles to ${RUNTIME_SA}"
for ROLE in \
  roles/bigquery.user \
  roles/bigquery.dataViewer \
  roles/cloudtrace.agent \
  roles/logging.logWriter \
  roles/storage.objectViewer; do
  gcloud projects add-iam-policy-binding "${PROJECT_ID}" \
    --member="serviceAccount:${RUNTIME_SA}" \
    --role="${ROLE}" \
    --condition=None \
    --quiet >/dev/null
done

if [[ -n "${SERVICE_ACCOUNT_EMAIL}" ]]; then
  echo ">> Granting deploy roles to ${SERVICE_ACCOUNT_EMAIL}"
  for ROLE in \
    roles/aiplatform.user \
    roles/storage.objectAdmin; do
    gcloud projects add-iam-policy-binding "${PROJECT_ID}" \
      --member="serviceAccount:${SERVICE_ACCOUNT_EMAIL}" \
      --role="${ROLE}" \
      --condition=None \
      --quiet >/dev/null
  done
fi

echo ">> Done."
