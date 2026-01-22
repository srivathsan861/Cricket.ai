import React from 'react';
import { ImprovementArea } from '../../types/player';
import './ImprovementCard.css';

interface ImprovementCardProps {
  improvement: ImprovementArea;
  index: number;
}

const ImprovementCard: React.FC<ImprovementCardProps> = ({ improvement, index }) => {
  const getPriorityColor = (priority: string) => {
    switch (priority.toLowerCase()) {
      case 'high': return '#dc3545';
      case 'medium': return '#ffc107';
      case 'low': return '#28a745';
      default: return '#6c757d';
    }
  };

  const getPriorityIcon = (priority: string) => {
    switch (priority.toLowerCase()) {
      case 'high': return '🔥';
      case 'medium': return '⚡';
      case 'low': return '📈';
      default: return '📝';
    }
  };

  return (
    <div className="improvement-card">
      <div className="improvement-header">
        <div className="improvement-index">{index + 1}</div>
        <h3 className="improvement-aspect">{improvement.aspect}</h3>
        <div 
          className="improvement-priority"
          style={{ backgroundColor: getPriorityColor(improvement.priority) }}
        >
          <span className="priority-icon">{getPriorityIcon(improvement.priority)}</span>
          <span className="priority-text">{improvement.priority} Priority</span>
        </div>
      </div>
      
      <div className="improvement-body">
        <div className="improvement-current">
          <span className="current-label">Current Level:</span>
          <span className="current-value">{improvement.current_level}</span>
        </div>
        
        <div className="improvement-suggestion">
          <h4>Improvement Suggestion:</h4>
          <p>{improvement.improvement_suggestion}</p>
        </div>
        
        <div className="improvement-tips">
          <h4>Action Steps:</h4>
          <ul>
            {improvement.improvement_suggestion.split('. ').map((step, i) => (
              step.trim() && <li key={i}>{step.trim()}</li>
            ))}
          </ul>
        </div>
      </div>
      
      <div className="improvement-footer">
        <div className="improvement-progress">
          <div className="progress-bar">
            <div 
              className="progress-fill"
              style={{ 
                width: improvement.priority === 'High' ? '80%' : 
                       improvement.priority === 'Medium' ? '60%' : '40%' 
              }}
            ></div>
          </div>
          <span className="progress-text">
            {improvement.priority === 'High' ? 'Focus Now' :
             improvement.priority === 'Medium' ? 'Work On' : 'Maintain'}
          </span>
        </div>
      </div>
    </div>
  );
};

export default ImprovementCard;