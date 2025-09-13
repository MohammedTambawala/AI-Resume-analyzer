import React, { useState } from 'react';

// Simple SVG Icon for loading state
const LoaderIcon = () => (
  <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
  </svg>
);

function App() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleFileChange = (event) => {
    setSelectedFile(event.target.files[0]);
    setAnalysisResult(null); // Reset previous results
    setError(null); // Reset previous errors
  };

  const handleAnalyze = async () => {
    if (!selectedFile) {
      setError("Please select a resume file first.");
      return;
    }

    setIsLoading(true);
    setError(null);
    setAnalysisResult(null);

    const formData = new FormData();
    formData.append('resume', selectedFile);

    try {
      // IMPORTANT: Replace with your actual backend URL if different
      const response = await fetch('http://127.0.0.1:5000/api/analyze', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errData = await response.json();
        throw new Error(errData.error || `HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      setAnalysisResult(data);

    } catch (err) {
      console.error("Error analyzing resume:", err);
      setError(err.message || "An unknown error occurred. Make sure the backend server is running.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="bg-slate-900 min-h-screen text-white font-sans p-4 sm:p-8">
      <div className="max-w-4xl mx-auto">
        
        {/* Header */}
        <header className="text-center mb-10">
          <h1 className="text-4xl sm:text-5xl font-bold text-cyan-400">ResumeScore AI</h1>
          <p className="text-slate-400 mt-2">Upload your resume to get instant, AI-powered feedback.</p>
        </header>

        {/* Upload Section */}
        <div className="bg-slate-800 p-6 rounded-xl shadow-lg border border-slate-700">
          <div className="flex flex-col sm:flex-row items-center gap-4">
            <input 
              type="file" 
              accept=".pdf"
              onChange={handleFileChange}
              className="block w-full text-sm text-slate-400 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-semibold file:bg-cyan-500 file:text-slate-900 hover:file:bg-cyan-600 flex-grow"
            />
            <button 
              onClick={handleAnalyze}
              disabled={isLoading || !selectedFile}
              className="w-full sm:w-auto flex items-center justify-center px-6 py-3 bg-cyan-500 text-slate-900 font-bold rounded-lg hover:bg-cyan-600 disabled:bg-slate-600 disabled:cursor-not-allowed transition-colors duration-200"
            >
              {isLoading ? <><LoaderIcon /> Analyzing...</> : 'Analyze Resume'}
            </button>
          </div>
          {selectedFile && <p className="text-sm text-slate-400 mt-3">Selected file: {selectedFile.name}</p>}
        </div>

        {/* Error Display */}
        {error && (
          <div className="mt-6 p-4 bg-red-900/50 text-red-300 border border-red-700 rounded-lg">
            <p><span className="font-bold">Error:</span> {error}</p>
          </div>
        )}

        {/* Results Dashboard */}
        {analysisResult && (
          <div className="mt-10">
            <h2 className="text-3xl font-bold text-cyan-400 mb-6 text-center">Analysis Report</h2>

            {/* Overall Score & Red Flags */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
              <div className="md:col-span-1 bg-slate-800 p-6 rounded-xl border border-slate-700 flex flex-col items-center justify-center">
                <h3 className="text-lg font-semibold text-slate-400 mb-2">Overall Score</h3>
                <p className="text-6xl font-bold text-cyan-400">{analysisResult.overallScore}<span className="text-3xl text-slate-500">/100</span></p>
              </div>
              <div className="md:col-span-2 bg-slate-800 p-6 rounded-xl border border-slate-700">
                <h3 className="text-lg font-semibold text-red-400 mb-3">🚩 Critical Red Flags</h3>
                {analysisResult.redFlags.length > 0 ? (
                  <ul className="list-disc list-inside space-y-2 text-red-300">
                    {analysisResult.redFlags.map((flag, index) => <li key={index}>{flag}</li>)}
                  </ul>
                ) : (
                  <p className="text-green-400">No critical red flags found. Great job!</p>
                )}
              </div>
            </div>

            {/* Category Breakdown */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {Object.entries(analysisResult.categories).map(([key, value]) => (
                <div key={key} className="bg-slate-800 p-6 rounded-xl border border-slate-700">
                  <div className="flex justify-between items-baseline mb-3">
                     <h4 className="text-xl font-bold capitalize text-cyan-400">{key.replace('_', ' ')}</h4>
                     <span className="text-2xl font-semibold text-cyan-400">{value.score}<span className="text-base text-slate-500">/10</span></span>
                  </div>
                  <div>
                    <h5 className="font-semibold text-slate-300 mb-2">Suggestions for Improvement:</h5>
                    <ul className="list-disc list-inside space-y-1 text-slate-400">
                      {value.suggestions.map((suggestion, index) => (
                        <li key={index}>{suggestion}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

      </div>
    </div>
  );
}

export default App;
