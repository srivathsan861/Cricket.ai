import React, { useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { OpponentAnalysisRequest, OpponentAnalysisResponse } from '../../types/player';
import { playerService } from '../../services/player';
import OpponentAnalysisForm from '../../components/player/OpponentAnalysisForm';
import ImprovementCard from '../../components/player/ImprovementCard';
import LoadingSpinner from '../../components/common/LoadingSpinner';
import Button from '../../components/common/Button';
import './Analysis.css';

const PlayerAnalysis: React.FC = () => {
  const { user } = useAuth();
  const [analysis, setAnalysis] = useState<OpponentAnalysisResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [analysisHistory, setAnalysisHistory] = useState<OpponentAnalysisResponse[]>([]);

  const handleAnalysisSubmit = async (data: OpponentAnalysisRequest) => {
    setIsLoading(true);
    setError(null);
    
    try {
      const response = await playerService.analyzeOpponent(data);
      const analysisResult = response.data;
      
      setAnalysis(analysisResult);
      setAnalysisHistory(prev => [analysisResult, ...prev.slice(0, 4)]);
      
      // Save to localStorage for history
      const savedAnalyses = JSON.parse(localStorage.getItem('player_analyses') || '[]');
      savedAnalyses.unshift({
        ...analysisResult,
        saved_at: new Date().toISOString()
      });
      localStorage.setItem('player_analyses', JSON.stringify(savedAnalyses.slice(0, 10)));
      
    } catch (err: any) {
      setError(err.message || 'Failed to perform analysis. Please try again.');
      console.error('Analysis error:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSaveAnalysis = () => {
    if (!analysis) return;
    
    // Save to backend
    // This would be implemented with an API call
    alert('Analysis saved! You can view it in your history.');
  };

  const handleExportAnalysis = () => {
    if (!analysis) return;
    
    const dataStr = JSON.stringify(analysis, null, 2);
    const dataUri = 'data:application/json;charset=utf-8,' + encodeURIComponent(dataStr);
    
    const exportFileDefaultName = `analysis_${analysis.player_name}_${new Date().toISOString().split('T')[0]}.json`;
    
    const linkElement = document.createElement('a');
    linkElement.setAttribute('href', dataUri);
    linkElement.setAttribute('download', exportFileDefaultName);
    linkElement.click();
  };

  return (
    <div className="player-analysis-page">
      <div className="page-header">
        <h1>Opponent Analysis</h1>
        <p>Get personalized analysis against your next opponent</p>
      </div>

      <div className="analysis-container">
        <div className="analysis-form-section">
          <div className="section-card">
            <h2>New Analysis</h2>
            <OpponentAnalysisForm
              onSubmit={handleAnalysisSubmit}
              isLoading={isLoading}
              initialData={{
                player_name: user?.name || '',
                player_team: user?.team || ''
              }}
            />
          </div>

          {analysisHistory.length > 0 && (
            <div className="section-card">
              <h3>Recent Analyses</h3>
              <div className="recent-analyses">
                {analysisHistory.map((item, index) => (
                  <div 
                    key={index} 
                    className="recent-analysis-item"
                    onClick={() => setAnalysis(item)}
                  >
                    <div className="recent-analysis-header">
                      <span className="player-name">{item.player_name}</span>
                      <span className="confidence-score">
                        {Math.round(item.confidence_score * 100)}% confidence
                      </span>
                    </div>
                    <div className="recent-analysis-details">
                      <span className="opponent">vs {item.players_to_watch[0]?.player_name || 'Opponent'}</span>
                      <span className="date">
                        {new Date(item.generated_at).toLocaleDateString()}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        <div className="analysis-results-section">
          {isLoading ? (
            <div className="loading-container">
              <LoadingSpinner size="large" message="Analyzing opponent..." />
            </div>
          ) : error ? (
            <div className="error-container">
              <div className="error-message">
                <h3>Analysis Failed</h3>
                <p>{error}</p>
                <Button 
                  onClick={() => setError(null)}
                  variant="outline"
                >
                  Try Again
                </Button>
              </div>
            </div>
          ) : analysis ? (
            <div className="analysis-results">
              <div className="results-header">
                <div className="results-title">
                  <h2>Analysis Results</h2>
                  <div className="model-info">
                    Model: <strong>{analysis.model_used}</strong>
                    <span className="confidence-badge">
                      {Math.round(analysis.confidence_score * 100)}% confidence
                    </span>
                  </div>
                </div>
                <div className="results-actions">
                  <Button
                    onClick={handleSaveAnalysis}
                    variant="outline"
                    size="small"
                  >
                    Save Analysis
                  </Button>
                  <Button
                    onClick={handleExportAnalysis}
                    variant="outline"
                    size="small"
                  >
                    Export JSON
                  </Button>
                  <Button
                    onClick={() => setAnalysis(null)}
                    variant="secondary"
                    size="small"
                  >
                    New Analysis
                  </Button>
                </div>
              </div>

              <div className="player-summary">
                <h3>Player: {analysis.player_name}</h3>
                <div className="summary-stats">
                  <div className="stat-item">
                    <span className="stat-label">Improvement Areas</span>
                    <span className="stat-value">{analysis.improvement_areas.length}</span>
                  </div>
                  <div className="stat-item">
                    <span className="stat-label">Players to Watch</span>
                    <span className="stat-value">{analysis.players_to_watch.length}</span>
                  </div>
                  <div className="stat-item">
                    <span className="stat-label">Model Confidence</span>
                    <span className="stat-value">{Math.round(analysis.confidence_score * 100)}%</span>
                  </div>
                </div>
              </div>

              <div className="improvement-areas-section">
                <h3>Areas for Improvement</h3>
                <div className="improvement-grid">
                  {analysis.improvement_areas.map((area, index) => (
                    <ImprovementCard
                      key={index}
                      improvement={area}
                      index={index}
                    />
                  ))}
                </div>
              </div>

              <div className="players-to-watch-section">
                <h3>Players to Watch</h3>
                <div className="players-grid">
                  {analysis.players_to_watch.map((player, index) => (
                    <div key={index} className="player-card">
                      <div className="player-header">
                        <h4>{player.player_name}</h4>
                        <span className={`threat-level threat-${player.threat_level.toLowerCase()}`}>
                          {player.threat_level} Threat
                        </span>
                      </div>
                      <div className="player-stats">
                        <div className="stat">
                          <span className="stat-label">Batting Avg</span>
                          <span className="stat-value">{player.batting_avg}</span>
                        </div>
                        <div className="stat">
                          <span className="stat-label">Strike Rate</span>
                          <span className="stat-value">{player.strike_rate}</span>
                        </div>
                        <div className="stat">
                          <span className="stat-label">Wickets</span>
                          <span className="stat-value">{player.wickets}</span>
                        </div>
                        <div className="stat">
                          <span className="stat-label">Economy</span>
                          <span className="stat-value">{player.economy}</span>
                        </div>
                      </div>
                      <div className="player-reason">
                        <p>{player.reason}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <div className="empty-state">
              <div className="empty-state-content">
                <div className="empty-state-icon">🏏</div>
                <h3>No Analysis Yet</h3>
                <p>Fill out the form to get personalized opponent analysis</p>
                <p className="empty-state-tip">
                  <strong>Tip:</strong> Include specific opponent players for more detailed analysis
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default PlayerAnalysis;