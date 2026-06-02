{{- define "northstar.env" -}}
- name: NORTHSTAR_MODE
  value: {{ .Values.global.mode | quote }}
- name: AUTH_ENABLED
  value: {{ .Values.auth.enabled | quote }}
- name: DATABASE_URL
  value: {{ .Values.postgres.url | quote }}
- name: REDIS_URL
  value: {{ .Values.redis.url | quote }}
- name: S3_ENDPOINT_URL
  value: {{ .Values.s3.endpoint | quote }}
- name: S3_BUCKET
  value: {{ .Values.s3.bucket | quote }}
- name: MLFLOW_TRACKING_URI
  value: {{ .Values.mlflow.uri | quote }}
- name: NIM_COSMOS_PREDICT_ENDPOINT
  value: {{ .Values.nim.cosmosPredict | quote }}
- name: NIM_COSMOS_TRANSFER_ENDPOINT
  value: {{ .Values.nim.cosmosTransfer | quote }}
- name: NIM_COSMOS_REASON_ENDPOINT
  value: {{ .Values.nim.cosmosReason | quote }}
- name: NIM_NEMOTRON_NANO_ENDPOINT
  value: {{ .Values.nim.nemotronNano | quote }}
- name: NIM_NEMOTRON_SUPER_ENDPOINT
  value: {{ .Values.nim.nemotronSuper | quote }}
- name: NIM_NEMOTRON_ULTRA_ENDPOINT
  value: {{ .Values.nim.nemotronUltra | quote }}
- name: NVIDIA_API_KEY
  valueFrom:
    secretKeyRef:
      name: northstar-secrets
      key: nvidia-api-key
      optional: true
{{- end -}}
