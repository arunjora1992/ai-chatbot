import React from 'react';
import axios from 'axios';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

function DocumentsModal({ isOpen, onClose, documents, onUpdate }) {
  const [uploadProgress, setUploadProgress] = React.useState(false);

  const handleFileUpload = async (event) => {
    const file = event.target.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);

    setUploadProgress(true);
    try {
      const response = await axios.post(`${API_URL}/upload`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      alert(`File uploaded successfully! ${response.data.chunks_created} chunks created.`);
      onUpdate();
    } catch (error) {
      console.error('Error uploading file:', error);
      alert('Error uploading file: ' + (error.response?.data?.detail || error.message));
    } finally {
      setUploadProgress(false);
      event.target.value = '';
    }
  };

  const handleDeleteDocument = async (filename) => {
    if (!window.confirm(`Are you sure you want to delete ${filename}?`)) return;

    try {
      await axios.delete(`${API_URL}/documents/${filename}`);
      alert('Document deleted successfully!');
      onUpdate();
    } catch (error) {
      console.error('Error deleting document:', error);
      alert('Error deleting document: ' + (error.response?.data?.detail || error.message));
    }
  };

  if (!isOpen) return null;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal documents-modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>📁 Document Management</h2>
          <button onClick={onClose} className="close-btn">
            ✕
          </button>
        </div>
        <div className="modal-content">
          <div className="upload-section">
            <label htmlFor="file-upload" className="upload-btn">
              {uploadProgress ? '⏳ Uploading...' : '📤 Upload Document'}
            </label>
            <input
              id="file-upload"
              type="file"
              accept=".pdf,.docx,.txt,.md"
              onChange={handleFileUpload}
              disabled={uploadProgress}
              style={{ display: 'none' }}
            />
            <p className="upload-hint">
              Supported formats: PDF, DOCX, TXT, MD
            </p>
          </div>

          <div className="documents-list">
            <h3>Uploaded Documents ({documents.length})</h3>
            {documents.length === 0 ? (
              <div className="no-documents">No documents uploaded yet</div>
            ) : (
              documents.map((doc, idx) => (
                <div key={idx} className="document-item">
                  <div className="document-info">
                    <div className="document-name">📄 {doc.name}</div>
                    <div className="document-meta">
                      {(doc.size / 1024).toFixed(2)} KB •{' '}
                      {new Date(doc.modified * 1000).toLocaleDateString()}
                    </div>
                  </div>
                  <button
                    onClick={() => handleDeleteDocument(doc.name)}
                    className="delete-doc-btn"
                    title="Delete"
                  >
                    🗑️
                  </button>
                </div>
              ))
            )}
          </div>
        </div>
        <div className="modal-footer">
          <button onClick={onClose} className="save-btn">
            Close
          </button>
        </div>
      </div>
    </div>
  );
}

export default DocumentsModal;
