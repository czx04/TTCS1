import { createContext, useContext, useMemo, useState } from 'react';

const AppStateContext = createContext(null);
const COMPARISON_SESSIONS_KEY = 'comparison_sessions';

export function AppStateProvider({ children }) {
  const [isAuthenticated, setIsAuthenticated] = useState(
    !!localStorage.getItem("access_token")
  );
  const [documents, setDocuments] = useState([]);
  const [selectedDocIds, setSelectedDocIds] = useState([]);
  const [report, setReport] = useState(null);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [comparisonSessions, setComparisonSessions] = useState(readComparisonSessions);

  const login = () => setIsAuthenticated(true);
  const logout = () => {
    localStorage.removeItem("access_token");
    setIsAuthenticated(false);
    setSelectedDocIds([]);
  };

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
    () => selectedDocIds.map((id) => documents.find((doc) => doc.id === id)).filter(Boolean),
    [documents, selectedDocIds]
  );

  const saveComparisonSession = (nextReport, docs) => {
    const [docA, docB] = docs;
    const session = {
      id: `${Date.now()}`,
      createdAt: new Date().toISOString(),
      title: `${docA?.name || nextReport.file_a || 'Tài liệu A'} vs ${docB?.name || nextReport.file_b || 'Tài liệu B'}`,
      docA: docA ? pickDocumentSnapshot(docA) : { name: nextReport.file_a },
      docB: docB ? pickDocumentSnapshot(docB) : { name: nextReport.file_b },
      report: nextReport,
    };

    const nextSessions = [session, ...comparisonSessions].slice(0, 20);
    persistComparisonSessions(nextSessions);
    setComparisonSessions(nextSessions);
    setActiveSessionId(session.id);
    setReport(nextReport);

    return session;
  };

  const openComparisonSession = (sessionId) => {
    const session = comparisonSessions.find((item) => item.id === sessionId);
    if (!session) return;

    setActiveSessionId(session.id);
    setReport(session.report);
  };

  const deleteComparisonSession = (sessionId) => {
    const nextSessions = comparisonSessions.filter((item) => item.id !== sessionId);
    persistComparisonSessions(nextSessions);
    setComparisonSessions(nextSessions);

    if (activeSessionId === sessionId) {
      setActiveSessionId(null);
      setReport(null);
    }
  };

  const value = {
    isAuthenticated,
    documents,
    report,
    setReport,
    activeSessionId,
    comparisonSessions,
    selectedDocIds,
    selectedDocs,
    login,
    logout,
    addUploadedFiles,
    toggleSelectDoc,
    clearSelection,
    setDocumentsFromServer,
    saveComparisonSession,
    openComparisonSession,
    deleteComparisonSession,
  };

  return <AppStateContext.Provider value={value}>{children}</AppStateContext.Provider>;
}

function readComparisonSessions() {
  try {
    const value = localStorage.getItem(COMPARISON_SESSIONS_KEY);
    const sessions = value ? JSON.parse(value) : [];
    return Array.isArray(sessions) ? sessions : [];
  } catch {
    return [];
  }
}

function persistComparisonSessions(sessions) {
  localStorage.setItem(COMPARISON_SESSIONS_KEY, JSON.stringify(sessions));
}

function pickDocumentSnapshot(doc) {
  return {
    id: doc.id,
    name: doc.name,
    size: doc.size,
    uploadedAt: doc.uploadedAt,
    status: doc.status,
  };
}

export function useAppState() {
  const context = useContext(AppStateContext);
  if (!context) {
    throw new Error('useAppState must be used inside AppStateProvider');
  }
  return context;
}
