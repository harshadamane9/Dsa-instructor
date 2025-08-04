import React, { useState, useRef, useEffect } from 'react';
import { Send, Bot, User, Trash2, BookOpen, Code, Brain } from 'lucide-react';
import './App.css';

function App() {
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const messagesEndRef = useRef(null);
  const backendUrl = process.env.REACT_APP_BACKEND_URL;

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const sendMessage = async () => {
    if (!inputMessage.trim() || isLoading) return;

    const userMessage = {
      text: inputMessage,
      sender: 'user',
      timestamp: new Date().toISOString()
    };

    setMessages(prev => [...prev, userMessage]);
    setInputMessage('');
    setIsLoading(true);

    try {
      const response = await fetch(`${backendUrl}/api/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: inputMessage,
          session_id: sessionId
        }),
      });

      if (!response.ok) {
        throw new Error('Network response was not ok');
      }

      const data = await response.json();
      
      if (!sessionId) {
        setSessionId(data.session_id);
      }

      const assistantMessage = {
        text: data.response,
        sender: 'assistant',
        isDsaRelated: data.is_dsa_related,
        timestamp: new Date().toISOString()
      };

      setMessages(prev => [...prev, assistantMessage]);

    } catch (error) {
      console.error('Error sending message:', error);
      const errorMessage = {
        text: 'Sorry, I encountered an error. Please try again.',
        sender: 'assistant',
        isDsaRelated: false,
        timestamp: new Date().toISOString()
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const clearChat = async () => {
    if (!sessionId) {
      setMessages([]);
      return;
    }

    try {
      await fetch(`${backendUrl}/api/clear-chat/${sessionId}`, {
        method: 'DELETE',
      });
      setMessages([]);
      setSessionId(null);
    } catch (error) {
      console.error('Error clearing chat:', error);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <div className="app">
      {/* Header */}
      <header className="header">
        <div className="header-content">
          <div className="logo-section">
            <div className="logo-icon">
              <Brain className="w-8 h-8" />
            </div>
            <div>
              <h1 className="logo-title">DSA Instructor</h1>
              <p className="logo-subtitle">Master Data Structures & Algorithms</p>
            </div>
          </div>
          <div className="header-stats">
            <div className="stat-item">
              <BookOpen className="w-5 h-5" />
              <span>Interactive Learning</span>
            </div>
            <div className="stat-item">
              <Code className="w-5 h-5" />
              <span>Code Examples</span>
            </div>
          </div>
        </div>
      </header>

      {/* Main Chat Container */}
      <div className="chat-container">
        {/* Welcome Message */}
        {messages.length === 0 && (
          <div className="welcome-section">
            <div className="welcome-card">
              <div className="welcome-icon">
                <Bot className="w-12 h-12" />
              </div>
              <h2 className="welcome-title">Welcome to DSA Instructor!</h2>
              <p className="welcome-text">
                I'm your personal Data Structures and Algorithms instructor. Ask me anything about:
              </p>
              <div className="topic-grid">
                <div className="topic-card">Arrays & Strings</div>
                <div className="topic-card">Trees & Graphs</div>
                <div className="topic-card">Dynamic Programming</div>
                <div className="topic-card">Sorting & Searching</div>
                <div className="topic-card">Time Complexity</div>
                <div className="topic-card">Interview Prep</div>
              </div>
              <p className="warning-text">
                ⚠️ I only answer DSA-related questions. Ask me about anything else and you'll regret it! 😤
              </p>
            </div>
          </div>
        )}

        {/* Messages */}
        <div className="messages-container">
          {messages.map((message, index) => (
            <div key={index} className={`message ${message.sender}`}>
              <div className="message-avatar">
                {message.sender === 'user' ? (
                  <User className="w-6 h-6" />
                ) : (
                  <Bot className={`w-6 h-6 ${message.isDsaRelated === false ? 'text-red-400' : ''}`} />
                )}
              </div>
              <div className={`message-content ${message.isDsaRelated === false ? 'rude-response' : ''}`}>
                <div className="message-text">
                  {message.text}
                </div>
                <div className="message-time">
                  {new Date(message.timestamp).toLocaleTimeString()}
                </div>
              </div>
            </div>
          ))}
          
          {isLoading && (
            <div className="message assistant">
              <div className="message-avatar">
                <Bot className="w-6 h-6" />
              </div>
              <div className="message-content">
                <div className="typing-indicator">
                  <div className="typing-dot"></div>
                  <div className="typing-dot"></div>
                  <div className="typing-dot"></div>
                </div>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input Section */}
        <div className="input-section">
          <div className="input-container">
            <textarea
              value={inputMessage}
              onChange={(e) => setInputMessage(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="Ask me about algorithms, data structures, complexity analysis..."
              className="message-input"
              rows="1"
              disabled={isLoading}
            />
            <div className="input-actions">
              <button
                onClick={clearChat}
                className="clear-button"
                title="Clear Chat"
              >
                <Trash2 className="w-5 h-5" />
              </button>
              <button
                onClick={sendMessage}
                disabled={!inputMessage.trim() || isLoading}
                className="send-button"
              >
                <Send className="w-5 h-5" />
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Footer */}
      <footer className="footer">
        <p>Powered by Gemini AI • Built for DSA Excellence</p>
      </footer>
    </div>
  );
}

export default App;