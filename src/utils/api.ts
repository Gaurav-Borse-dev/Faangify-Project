/**
 * API Client for FAANGify Backend
 * 
 * This module provides functions to interact with the Flask backend API.
 * Replace localStorage usage with these API calls.
 */

const API_BASE_URL = (import.meta as any).env?.VITE_API_URL || 'http://localhost:5000/api';

// Helper function to get auth token
const getAuthToken = (): string | null => {
  return localStorage.getItem('faangify-token');
};

// Helper function to handle API responses
const handleResponse = async (response: Response) => {
  if (!response.ok) {
    const error = await response.json().catch(() => ({ error: 'An error occurred' }));
    throw new Error(error.error || `HTTP error! status: ${response.status}`);
  }
  return response.json();
};

// Helper function to make authenticated requests
const authFetch = async (url: string, options: RequestInit = {}) => {
  const token = getAuthToken();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> || {}),
  };

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  
  const response = await fetch(`${API_BASE_URL}${url}`, {
    ...options,
    headers,
  });
  
  return handleResponse(response);
};

// ============================================================================
// AUTHENTICATION API
// ============================================================================

export const authAPI = {
  /**
   * Register a new user
   */
  register: async (userData: {
    name: string;
    email?: string;
    phone?: string;
    password: string;
    contactMethod: 'email' | 'phone';
  }) => {
    const data = await authFetch('/auth/register', {
      method: 'POST',
      body: JSON.stringify(userData),
    });
    
    // Store token
    if (data.access_token) {
      localStorage.setItem('faangify-token', data.access_token);
    }
    
    return data;
  },

  /**
   * Login user
   */
  login: async (credentials: {
    email?: string;
    phone?: string;
    password: string;
  }) => {
    const data = await authFetch('/auth/login', {
      method: 'POST',
      body: JSON.stringify(credentials),
    });
    
    // Store token
    if (data.access_token) {
      localStorage.setItem('faangify-token', data.access_token);
    }
    
    return data;
  },

  /**
   * Social login (Google, GitHub, LinkedIn)
   */
  socialLogin: async (socialData: {
    email: string;
    name: string;
    provider: 'google' | 'github' | 'linkedin';
    avatar?: string;
  }) => {
    const data = await authFetch('/auth/social-login', {
      method: 'POST',
      body: JSON.stringify(socialData),
    });
    
    // Store token
    if (data.access_token) {
      localStorage.setItem('faangify-token', data.access_token);
    }
    
    return data;
  },

  /**
   * Get current user info
   */
  getCurrentUser: async () => {
    return authFetch('/auth/me');
  },

  /**
   * Update user profile
   */
  updateProfile: async (updateData: {
    name?: string;
    avatar?: string;
    phone?: string;
    bio?: string;
    targetCompany?: string;
    targetRole?: string;
  }) => {
    return authFetch('/auth/update-profile', {
      method: 'PUT',
      body: JSON.stringify(updateData),
    });
  },

  /**
   * Logout user
   */
  logout: () => {
    localStorage.removeItem('faangify-token');
  },
};

// ============================================================================
// PROGRESS API
// ============================================================================

export const progressAPI = {
  /**
   * Get user's progress
   */
  getProgress: async () => {
    return authFetch('/progress/');
  },

  /**
   * Get progress for specific question
   */
  getQuestionProgress: async (questionId: string) => {
    return authFetch(`/progress/question/${questionId}`);
  },

  /**
   * Record question completion
   */
  completeQuestion: async (completionData: {
    question_id: string;
    code: string;
    time_taken: number;
    language?: string;
  }) => {
    return authFetch('/progress/complete', {
      method: 'POST',
      body: JSON.stringify(completionData),
    });
  },

  /**
   * Get user statistics
   */
  getStats: async () => {
    return authFetch('/progress/stats');
  },
};

// ============================================================================
// BOOKMARKS API
// ============================================================================

export const bookmarksAPI = {
  /**
   * Get all bookmarks
   */
  getBookmarks: async () => {
    return authFetch('/bookmarks/');
  },

  /**
   * Add a bookmark
   */
  addBookmark: async (bookmarkData: {
    question_id: string;
    notes?: string;
    tags?: string[];
  }) => {
    return authFetch('/bookmarks/', {
      method: 'POST',
      body: JSON.stringify(bookmarkData),
    });
  },

  /**
   * Update a bookmark
   */
  updateBookmark: async (bookmarkId: string, updateData: {
    notes?: string;
    tags?: string[];
  }) => {
    return authFetch(`/bookmarks/${bookmarkId}`, {
      method: 'PUT',
      body: JSON.stringify(updateData),
    });
  },

  /**
   * Remove a bookmark
   */
  removeBookmark: async (bookmarkId: string) => {
    return authFetch(`/bookmarks/${bookmarkId}`, {
      method: 'DELETE',
    });
  },
};

// ============================================================================
// STUDY NOTES API
// ============================================================================

export const studyNotesAPI = {
  /**
   * Get all study notes
   */
  getNotes: async () => {
    return authFetch('/study-notes/');
  },

  /**
   * Create a new note
   */
  createNote: async (noteData: {
    title: string;
    content: string;
    category?: string;
    tags?: string[];
    question_id?: string;
  }) => {
    return authFetch('/study-notes/', {
      method: 'POST',
      body: JSON.stringify(noteData),
    });
  },

  /**
   * Update a note
   */
  updateNote: async (noteId: string, updateData: {
    title?: string;
    content?: string;
    category?: string;
    tags?: string[];
  }) => {
    return authFetch(`/study-notes/${noteId}`, {
      method: 'PUT',
      body: JSON.stringify(updateData),
    });
  },

  /**
   * Delete a note
   */
  deleteNote: async (noteId: string) => {
    return authFetch(`/study-notes/${noteId}`, {
      method: 'DELETE',
    });
  },
};

// ============================================================================
// FLASHCARDS API
// ============================================================================

export const flashcardsAPI = {
  /**
   * Get all flashcard decks
   */
  getDecks: async () => {
    return authFetch('/flashcards/decks');
  },

  /**
   * Create a new deck
   */
  createDeck: async (deckData: {
    name: string;
    description?: string;
    category?: string;
  }) => {
    return authFetch('/flashcards/decks', {
      method: 'POST',
      body: JSON.stringify(deckData),
    });
  },

  /**
   * Get cards in a deck
   */
  getCards: async (deckId: string) => {
    return authFetch(`/flashcards/${deckId}`);
  },

  /**
   * Create a new flashcard
   */
  createCard: async (cardData: {
    deck_id: string;
    front: string;
    back: string;
  }) => {
    return authFetch('/flashcards/', {
      method: 'POST',
      body: JSON.stringify(cardData),
    });
  },

  /**
   * Review a flashcard (spaced repetition)
   */
  reviewCard: async (cardId: string, quality: number) => {
    return authFetch(`/flashcards/${cardId}/review`, {
      method: 'POST',
      body: JSON.stringify({ quality }),
    });
  },
};

// ============================================================================
// RESUME API
// ============================================================================

export const resumeAPI = {
  /**
   * Upload and analyze resume
   */
  uploadResume: async (formData: FormData) => {
    const token = getAuthToken();
    const headers: HeadersInit = {};

    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    const response = await fetch(`${API_BASE_URL}/resume/upload`, {
      method: 'POST',
      headers,
      body: formData,
    });

    return handleResponse(response);
  },

  /**
   * Get resume analysis by ID
   */
  getAnalysis: async (resumeId: string) => {
    return authFetch(`/resume/analyze/${resumeId}`);
  },

  /**
   * List user's resumes
   */
  listResumes: async () => {
    return authFetch('/resume/list');
  },
};

// ============================================================================
// CODING API
// ============================================================================

export const codingAPI = {
  /**
   * Submit code for execution
   */
  submitCode: async (submissionData: {
    code: string;
    language: string;
    problemId?: string;
    stdin?: string;
    testCases?: Array<{ input: string; expectedOutput: string }>;
  }) => {
    return authFetch('/coding/submit', {
      method: 'POST',
      body: JSON.stringify(submissionData),
    });
  },

  /**
   * Run code without saving
   */
  runCode: async (runData: {
    code: string;
    language: string;
    stdin?: string;
  }) => {
    return authFetch('/coding/run', {
      method: 'POST',
      body: JSON.stringify(runData),
    });
  },

  /**
   * Get supported languages
   */
  getLanguages: async () => {
    return authFetch('/coding/languages');
  },

  /**
   * Get submission history
   */
  getSubmissions: async (params?: { limit?: number; problemId?: string }) => {
    const queryParams = new URLSearchParams();
    if (params?.limit) queryParams.append('limit', params.limit.toString());
    if (params?.problemId) queryParams.append('problemId', params.problemId);

    const query = queryParams.toString();
    return authFetch(`/coding/submissions${query ? `?${query}` : ''}`);
  },

  /**
   * Get submission status
   */
  getSubmissionStatus: async (token: string) => {
    return authFetch(`/coding/status/${token}`);
  },
};

// ============================================================================
// INTERVIEW API
// ============================================================================

export const interviewAPI = {
  /**
   * Start a new interview session
   */
  startSession: async (sessionData: {
    interview_type?: string;
    company?: string;
    questions?: any[];
    duration_minutes?: number;
  }) => {
    return authFetch('/interview/start', {
      method: 'POST',
      body: JSON.stringify(sessionData),
    });
  },

  /**
   * Upload media file for interview
   */
  uploadMedia: async (formData: FormData) => {
    const token = getAuthToken();
    const headers: HeadersInit = {};

    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    const response = await fetch(`${API_BASE_URL}/interview/upload`, {
      method: 'POST',
      headers,
      body: formData,
    });

    return handleResponse(response);
  },

  /**
   * Analyze interview session
   */
  analyzeInterview: async (analysisData: {
    session_id: string;
  }) => {
    return authFetch('/interview/analyze', {
      method: 'POST',
      body: JSON.stringify(analysisData),
    });
  },

  /**
   * Get interview report
   */
  getReport: async (sessionId: string) => {
    return authFetch(`/interview/${sessionId}/report`);
  },

  /**
   * Get interview history
   */
  getHistory: async () => {
    return authFetch('/interview/history');
  },
};

// ============================================================================
// HEALTH CHECK
// ============================================================================

export const healthCheck = async () => {
  const response = await fetch(`${API_BASE_URL.replace('/api', '')}/api/health`);
  return handleResponse(response);
};

export default {
  auth: authAPI,
  progress: progressAPI,
  bookmarks: bookmarksAPI,
  studyNotes: studyNotesAPI,
  flashcards: flashcardsAPI,
  resume: resumeAPI,
  coding: codingAPI,
  interview: interviewAPI,
  healthCheck,
};
