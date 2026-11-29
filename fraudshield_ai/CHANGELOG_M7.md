# Milestone 7 preview — changes from M6.3

- Added `fraudshield/dashboard/upload_workflow.py` for input validation and actual sequential calls to anomaly scoring, behavioral detection (where available), graph analysis (where available), RAG retrieval, risk/critic and review queue generation.
- Added `fraudshield/dashboard/upload_ui.py` for CSV/XLSX upload, column mapping, stage-status updates, findings, human-review and downloads.
- Updated `fraudshield/dashboard/app.py` only to add a workspace selector and route to the upload interface; all seven original M6.3 synthetic dashboard sections remain.
- Added `tests/test_milestone7_upload.py`, `MILESTONE_7_UPLOAD_GUIDE.md` and the `openpyxl` dependency for XLSX.
- No changes to ML, graph, RAG, risk, synthetic LangGraph workflows or synthetic saved outputs.
- **Not implemented:** authenticated permanent review store, LangGraph interrupt/resume for uploads, calibrated production detector, actual concurrent execution or secure confidential-data hosting.
