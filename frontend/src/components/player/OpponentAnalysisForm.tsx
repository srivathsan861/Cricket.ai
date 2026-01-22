import React, { useState } from 'react';
import { OpponentAnalysisRequest } from '../../types/player';
import Input from '../common/Input';
import Button from '../common/Button';
import './OpponentAnalysisForm.css';

interface OpponentAnalysisFormProps {
  onSubmit: (data: OpponentAnalysisRequest) => Promise<void>;
  isLoading?: boolean;
  initialData?: Partial<OpponentAnalysisRequest>;
}

const OpponentAnalysisForm: React.FC<OpponentAnalysisFormProps> = ({
  onSubmit,
  isLoading = false,
  initialData = {}
}) => {
  const [formData, setFormData] = useState<OpponentAnalysisRequest>({
    player_name: initialData.player_name || '',
    player_team: initialData.player_team || '',
    opponent_team: initialData.opponent_team || '',
    opponent_players: initialData.opponent_players || [],
    match_type: initialData.match_type || 'T20'
  });

  const [opponentPlayerInput, setOpponentPlayerInput] = useState('');

  const teams = ['MI', 'CSK', 'RCB', 'KKR', 'DC', 'SRH', 'RR', 'PBKS', 'GT', 'LSG'];

  const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: value }));
  };

  const handleAddPlayer = () => {
    if (opponentPlayerInput.trim()) {
      setFormData(prev => ({
        ...prev,
        opponent_players: [...prev.opponent_players, opponentPlayerInput.trim()]
      }));
      setOpponentPlayerInput('');
    }
  };

  const handleRemovePlayer = (index: number) => {
    setFormData(prev => ({
      ...prev,
      opponent_players: prev.opponent_players.filter((_, i) => i !== index)
    }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!formData.player_name || !formData.player_team || !formData.opponent_team) {
      alert('Please fill in all required fields');
      return;
    }
    await onSubmit(formData);
  };

  return (
    <form className="opponent-analysis-form" onSubmit={handleSubmit}>
      <div className="form-section">
        <h3 className="form-section-title">Player Information</h3>
        <div className="form-grid">
          <Input
            label="Player Name *"
            name="player_name"
            value={formData.player_name}
            onChange={handleChange}
            placeholder="Enter player name"
            required
            fullWidth
          />
          
          <div className="form-field">
            <label className="form-label">Player Team *</label>
            <select
              name="player_team"
              value={formData.player_team}
              onChange={handleChange}
              className="form-select"
              required
            >
              <option value="">Select your team</option>
              {teams.map(team => (
                <option key={team} value={team}>{team}</option>
              ))}
            </select>
          </div>
        </div>
      </div>

      <div className="form-section">
        <h3 className="form-section-title">Opponent Information</h3>
        <div className="form-grid">
          <div className="form-field">
            <label className="form-label">Opponent Team *</label>
            <select
              name="opponent_team"
              value={formData.opponent_team}
              onChange={handleChange}
              className="form-select"
              required
            >
              <option value="">Select opponent team</option>
              {teams.map(team => (
                <option key={team} value={team}>{team}</option>
              ))}
            </select>
          </div>

          <div className="form-field">
            <label className="form-label">Match Type</label>
            <select
              name="match_type"
              value={formData.match_type}
              onChange={handleChange}
              className="form-select"
            >
              <option value="T20">T20</option>
              <option value="ODI">ODI</option>
            </select>
          </div>
        </div>
      </div>

      <div className="form-section">
        <h3 className="form-section-title">Key Opponent Players</h3>
        <p className="form-help-text">Add key players from the opponent team to get specific analysis</p>
        
        <div className="player-input-group">
          <Input
            value={opponentPlayerInput}
            onChange={(e) => setOpponentPlayerInput(e.target.value)}
            placeholder="Enter player name"
            onKeyPress={(e) => {
              if (e.key === 'Enter') {
                e.preventDefault();
                handleAddPlayer();
              }
            }}
            fullWidth
          />
          <Button
            type="button"
            onClick={handleAddPlayer}
            variant="outline"
            className="add-player-button"
          >
            Add Player
          </Button>
        </div>

        {formData.opponent_players.length > 0 && (
          <div className="player-list">
            <h4>Selected Players ({formData.opponent_players.length})</h4>
            <div className="player-tags">
              {formData.opponent_players.map((player, index) => (
                <div key={index} className="player-tag">
                  <span>{player}</span>
                  <button
                    type="button"
                    onClick={() => handleRemovePlayer(index)}
                    className="remove-player-button"
                  >
                    ×
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      <div className="form-actions">
        <Button
          type="submit"
          variant="primary"
          size="large"
          loading={isLoading}
          fullWidth
        >
          {isLoading ? 'Analyzing...' : 'Analyze Opponent'}
        </Button>
      </div>
    </form>
  );
};

export default OpponentAnalysisForm;