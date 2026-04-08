import { createContext, useContext, useMemo, useState } from 'react';
import { mockDocuments, mockReport } from './data/mockData';

const AppStateContext = createContext(null);

export function AppStateProvider({ children }) {
  // const [isAuthenticated, setIsAuthenticated] = useState(false); // origin
  const [isAuthenticated, setIsAuthenticated] = useState(
    !!localStorage.getItem("access_token")
  );
  // const [documents, setDocuments] = useState(mockDocuments);
  const [documents, setDocuments] = useState([]);
  const [selectedDocIds, setSelectedDocIds] = useState([]);
  // const [report] = useState(mockReport); // origin
  const [report, setReport] = useState(null);

  const login = () => setIsAuthenticated(true);
  const logout = () => {
    localStorage.removeItem("access_token");
    setIsAuthenticated(false);
    setSelectedDocIds([]);
  };

  // const addUploadedFiles = (files) => {
  //   const newItems = files.map((file, index) => ({
  //     id: `${Date.now()}-${index}`,
  //     name: file.name,
  //     type: file.type || inferType(file.name),
  //     size: `${(file.size / 1024).toFixed(1)} KB`,
  //     uploadedAt: new Date().toLocaleString('vi-VN'),
  //     status: 'ready',
  //     source: 'local-upload',
  //   }));
  //   setDocuments((prev) => [...newItems, ...prev]);
  // };
  const setDocumentsFromServer = (docs) => {
  setDocuments(docs);
};

  const addUploadedFiles = (newDocs) => {
    setDocuments(prev => [...newDocs, ...prev]);
  };

  const toggleSelectDoc = (docId) => {
    setSelectedDocIds((prev) => {
      if (prev.includes(docId)) {
        return prev.filter((id) => id !== docId);
      }
      if (prev.length >= 2) {
        return [prev[1], docId];
      }
      return [...prev, docId];
    });
  };

  const clearSelection = () => setSelectedDocIds([]);

  const selectedDocs = useMemo(
    () => documents.filter((doc) => selectedDocIds.includes(doc.id)),
    [documents, selectedDocIds]
  );

  const value = {
    isAuthenticated,
    documents,
    report,
    setReport,
    selectedDocIds,
    selectedDocs,
    login,
    logout,
    addUploadedFiles,
    toggleSelectDoc,
    clearSelection,
    setDocumentsFromServer,
  };

  return <AppStateContext.Provider value={value}>{children}</AppStateContext.Provider>;
}

function inferType(fileName) {
  const lower = fileName.toLowerCase();
  if (lower.endsWith('.pdf')) return 'application/pdf';
  if (lower.endsWith('.docx')) return 'application/vnd.openxmlformats-officedocument.wordprocessingml.document';
  if (lower.endsWith('.doc')) return 'application/msword';
  if (lower.endsWith('.txt')) return 'text/plain';
  return 'application/octet-stream';
}

export function useAppState() {
  const context = useContext(AppStateContext);
  if (!context) {
    throw new Error('useAppState must be used inside AppStateProvider');
  }
  return context;
}
