# Flask API Server for AI Email Assistant
# File: app.py

from flask import Flask, jsonify, request, render_template_string
from flask_cors import CORS
import json
from datetime import datetime
import os
import sys

# Import our email assistant (assuming main.py is in the same directory)
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from main import AIEmailAssistant

app = Flask(__name__)
CORS(app)  # Enable CORS for React frontend

# Initialize the email assistant
assistant = AIEmailAssistant()

@app.route('/')
def index():
    """Serve a simple HTML page with embedded React dashboard"""
    return render_template_string('''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Email Assistant Dashboard</title>
    <script src="https://unpkg.com/react@18/umd/react.production.min.js"></script>
    <script src="https://unpkg.com/react-dom@18/umd/react-dom.production.min.js"></script>
    <script src="https://unpkg.com/@babel/standalone/babel.min.js"></script>
    <script src="https://unpkg.com/recharts@2.8.0/umd/Recharts.js"></script>
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        .line-clamp-2 {
            overflow: hidden;
            display: -webkit-box;
            -webkit-box-orient: vertical;
            -webkit-line-clamp: 2;
        }
    </style>
</head>
<body>
    <div id="root"></div>
    
    <script type="text/babel">
        const { useState, useEffect } = React;
        const { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } = Recharts;
        
        // Lucide React Icons (simplified)
        const Mail = () => (
            <svg className="h-8 w-8" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 8l7.89 4.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
            </svg>
        );
        
        const Clock = () => (
            <svg className="h-8 w-8" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
        );
        
        const CheckCircle = () => (
            <svg className="h-8 w-8" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
        );
        
        const TrendingUp = () => (
            <svg className="h-8 w-8" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
            </svg>
        );
        
        const User = () => (
            <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
            </svg>
        );

        const Dashboard = () => {
            const [emails, setEmails] = useState([]);
            const [analytics, setAnalytics] = useState({});
            const [selectedEmail, setSelectedEmail] = useState(null);
            const [editingResponse, setEditingResponse] = useState('');
            const [loading, setLoading] = useState(true);

            useEffect(() => {
                fetchData();
            }, []);

            const fetchData = async () => {
                try {
                    const [emailsRes, analyticsRes] = await Promise.all([
                        fetch('/api/emails'),
                        fetch('/api/analytics')
                    ]);
                    
                    const emailsData = await emailsRes.json();
                    const analyticsData = await analyticsRes.json();
                    
                    setEmails(emailsData);
                    setAnalytics(analyticsData);
                    setLoading(false);
                } catch (error) {
                    console.error('Error fetching data:', error);
                    setLoading(false);
                }
            };

            const getPriorityColor = (priority) => {
                switch (priority) {
                    case 'urgent': return 'bg-red-100 text-red-800 border-red-200';
                    case 'high': return 'bg-orange-100 text-orange-800 border-orange-200';
                    default: return 'bg-blue-100 text-blue-800 border-blue-200';
                }
            };

            const getSentimentColor = (sentiment) => {
                switch (sentiment) {
                    case 'positive': return 'bg-green-100 text-green-800';
                    case 'negative': return 'bg-red-100 text-red-800';
                    default: return 'bg-gray-100 text-gray-800';
                }
            };

            const handleEmailClick = (email) => {
                setSelectedEmail(email);
                setEditingResponse(email.ai_response);
            };

            const handleSendResponse = async () => {
                try {
                    await fetch(`/api/emails/${selectedEmail.id}/respond`, {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({response: editingResponse})
                    });
                    
                    await fetchData(); // Refresh data
                    setSelectedEmail(null);
                } catch (error) {
                    console.error('Error sending response:', error);
                }
            };

            if (loading) {
                return <div className="min-h-screen bg-gray-50 flex items-center justify-center">
                    <div className="text-xl text-gray-600">Loading...</div>
                </div>;
            }

            // Prepare chart data
            const sentimentChartData = Object.entries(analytics.sentiment_distribution || {}).map(([key, value]) => ({
                name: key.charAt(0).toUpperCase() + key.slice(1),
                value: value
            }));

            const priorityChartData = Object.entries(analytics.priority_distribution || {}).map(([key, value]) => ({
                name: key.charAt(0).toUpperCase() + key.slice(1),
                count: value
            }));

            const COLORS = ['#10B981', '#EF4444', '#6B7280'];

            return (
                <div className="min-h-screen bg-gray-50 p-6">
                    <div className="max-w-7xl mx-auto">
                        <div className="mb-8">
                            <h1 className="text-3xl font-bold text-gray-900 mb-2">AI Email Assistant Dashboard</h1>
                            <p className="text-gray-600">Intelligent email processing and response generation</p>
                        </div>

                        {/* Analytics Cards */}
                        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
                            <div className="bg-white rounded-lg p-6 shadow-sm border border-gray-200">
                                <div className="flex items-center justify-between">
                                    <div>
                                        <p className="text-sm font-medium text-gray-600">Total Emails</p>
                                        <p className="text-2xl font-bold text-gray-900">{emails.length}</p>
                                    </div>
                                    <Mail />
                                </div>
                            </div>

                            <div className="bg-white rounded-lg p-6 shadow-sm border border-gray-200">
                                <div className="flex items-center justify-between">
                                    <div>
                                        <p className="text-sm font-medium text-gray-600">Pending</p>
                                        <p className="text-2xl font-bold text-orange-600">{analytics.emails_pending || 0}</p>
                                    </div>
                                    <Clock />
                                </div>
                            </div>

                            <div className="bg-white rounded-lg p-6 shadow-sm border border-gray-200">
                                <div className="flex items-center justify-between">
                                    <div>
                                        <p className="text-sm font-medium text-gray-600">Resolved</p>
                                        <p className="text-2xl font-bold text-green-600">{analytics.emails_resolved || 0}</p>
                                    </div>
                                    <CheckCircle />
                                </div>
                            </div>

                            <div className="bg-white rounded-lg p-6 shadow-sm border border-gray-200">
                                <div className="flex items-center justify-between">
                                    <div>
                                        <p className="text-sm font-medium text-gray-600">Response Rate</p>
                                        <p className="text-2xl font-bold text-purple-600">
                                            {Math.round(((analytics.emails_resolved || 0) / Math.max(emails.length, 1)) * 100)}%
                                        </p>
                                    </div>
                                    <TrendingUp />
                                </div>
                            </div>
                        </div>

                        {/* Charts */}
                        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
                            <div className="bg-white rounded-lg p-6 shadow-sm border border-gray-200">
                                <h3 className="text-lg font-semibold text-gray-900 mb-4">Priority Distribution</h3>
                                <ResponsiveContainer width="100%" height={250}>
                                    <BarChart data={priorityChartData}>
                                        <CartesianGrid strokeDasharray="3 3" />
                                        <XAxis dataKey="name" />
                                        <YAxis />
                                        <Tooltip />
                                        <Bar dataKey="count" fill="#3B82F6" />
                                    </BarChart>
                                </ResponsiveContainer>
                            </div>

                            <div className="bg-white rounded-lg p-6 shadow-sm border border-gray-200">
                                <h3 className="text-lg font-semibold text-gray-900 mb-4">Sentiment Analysis</h3>
                                <ResponsiveContainer width="100%" height={250}>
                                    <PieChart>
                                        <Pie
                                            data={sentimentChartData}
                                            cx="50%"
                                            cy="50%"
                                            labelLine={false}
                                            label={({name, percent}) => `${name} ${(percent * 100).toFixed(0)}%`}
                                            outerRadius={80}
                                            fill="#8884d8"
                                            dataKey="value"
                                        >
                                            {sentimentChartData.map((entry, index) => (
                                                <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                                            ))}
                                        </Pie>
                                        <Tooltip />
                                    </PieChart>
                                </ResponsiveContainer>
                            </div>
                        </div>

                        {/* Email List */}
                        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                            <div className="lg:col-span-2 bg-white rounded-lg shadow-sm border border-gray-200">
                                <div className="p-6 border-b border-gray-200">
                                    <h3 className="text-lg font-semibold text-gray-900">Support Emails</h3>
                                    <p className="text-sm text-gray-600 mt-1">Sorted by priority and urgency</p>
                                </div>
                                <div className="divide-y divide-gray-200 max-h-96 overflow-y-auto">
                                    {emails.map((email) => (
                                        <div
                                            key={email.id}
                                            className={`p-4 hover:bg-gray-50 cursor-pointer transition-colors ${
                                                selectedEmail?.id === email.id ? 'bg-blue-50 border-l-4 border-l-blue-500' : ''
                                            }`}
                                            onClick={() => handleEmailClick(email)}
                                        >
                                            <div className="flex items-start justify-between mb-2">
                                                <div className="flex items-center space-x-2">
                                                    <User />
                                                    <span className="text-sm font-medium text-gray-900">{email.sender}</span>
                                                </div>
                                                <div className="flex items-center space-x-2">
                                                    <span className={`px-2 py-1 text-xs font-medium rounded-full border ${getPriorityColor(email.priority)}`}>
                                                        {email.priority.toUpperCase()}
                                                    </span>
                                                    <span className={`px-2 py-1 text-xs font-medium rounded-full ${getSentimentColor(email.sentiment)}`}>
                                                        {email.sentiment}
                                                    </span>
                                                </div>
                                            </div>
                                            
                                            <h4 className="text-sm font-medium text-gray-900 mb-1">{email.subject}</h4>
                                            <p className="text-sm text-gray-600 line-clamp-2">{email.body}</p>
                                            
                                            <div className="flex items-center justify-between mt-3">
                                                <div className="flex items-center space-x-4">
                                                    <span className="text-xs text-gray-500">
                                                        Issue: {email.extracted_info?.issue_type?.replace('_', ' ') || 'General'}
                                                    </span>
                                                    <span className="text-xs text-gray-500">Score: {email.urgency_score}</span>
                                                </div>
                                                <span className="text-xs text-gray-500">{email.received_date}</span>
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            </div>

                            {/* Email Detail Panel */}
                            <div className="bg-white rounded-lg shadow-sm border border-gray-200">
                                {selectedEmail ? (
                                    <div className="p-6">
                                        <div className="border-b border-gray-200 pb-4 mb-4">
                                            <h3 className="text-lg font-semibold text-gray-900">Email Details</h3>
                                            <div className="mt-2 space-y-2">
                                                <p className="text-sm"><span className="font-medium">From:</span> {selectedEmail.sender}</p>
                                                <p className="text-sm"><span className="font-medium">Subject:</span> {selectedEmail.subject}</p>
                                                <p className="text-sm"><span className="font-medium">Date:</span> {selectedEmail.received_date}</p>
                                            </div>
                                        </div>

                                        <div className="mb-4">
                                            <h4 className="font-medium text-gray-900 mb-2">AI Response</h4>
                                            <textarea
                                                value={editingResponse}
                                                onChange={(e) => setEditingResponse(e.target.value)}
                                                className="w-full h-48 text-sm border border-gray-300 rounded-md p-3 resize-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                                                placeholder="AI generated response..."
                                            />
                                        </div>

                                        <div className="flex space-x-3">
                                            <button
                                                onClick={handleSendResponse}
                                                className="flex-1 bg-blue-600 text-white px-4 py-2 rounded-md text-sm font-medium hover:bg-blue-700"
                                            >
                                                Send Response
                                            </button>
                                            <button
                                                onClick={() => setSelectedEmail(null)}
                                                className="px-4 py-2 border border-gray-300 text-gray-700 rounded-md text-sm font-medium hover:bg-gray-50"
                                            >
                                                Close
                                            </button>
                                        </div>
                                    </div>
                                ) : (
                                    <div className="p-6 text-center text-gray-500">
                                        <Mail />
                                        <p className="mt-4">Select an email to view details</p>
                                    </div>
                                )}
                            </div>
                        </div>
                    </div>
                </div>
            );
        };

        ReactDOM.render(<Dashboard />, document.getElementById('root'));
    </script>
</body>
</html>
    ''')

@app.route('/api/process', methods=['POST'])
def process_emails():
    """Process emails and return results"""
    try:
        # Process emails using our assistant
        processed_emails = assistant.process_emails(use_sample_data=True)
        
        # Convert to JSON serializable format
        emails_data = []
        for email in processed_emails:
            email_dict = {
                'id': hash(email.sender + email.subject + email.received_date),
                'sender': email.sender,
                'subject': email.subject,
                'body': email.body,
                'received_date': email.received_date,
                'sentiment': email.sentiment,
                'priority': email.priority,
                'urgency_score': email.urgency_score,
                'extracted_info': email.extracted_info,
                'ai_response': email.ai_response,
                'status': email.status
            }
            emails_data.append(email_dict)
        
        return jsonify(emails_data)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/emails')
def get_emails():
    """Get all processed emails"""
    try:
        emails = assistant.get_all_emails()
        return jsonify(emails)
    except Exception as e:
        # If database is empty, process sample data first
        processed_emails = assistant.process_emails(use_sample_data=True)
        emails = assistant.get_all_emails()
        return jsonify(emails)

@app.route('/api/analytics')
def get_analytics():
    """Get analytics data"""
    try:
        analytics = assistant.get_analytics()
        return jsonify(analytics)
    except Exception as e:
        return jsonify({
            'total_emails_24h': 0,
            'sentiment_distribution': {},
            'priority_distribution': {},
            'status_distribution': {},
            'emails_resolved': 0,
            'emails_pending': 0
        })

@app.route('/api/emails/<int:email_id>/respond', methods=['POST'])
def respond_to_email(email_id):
    """Mark email as responded and update response"""
    try:
        data = request.json
        response_text = data.get('response', '')
        
        # Update email status in database
        cursor = assistant.conn.cursor()
        cursor.execute(
            "UPDATE emails SET status = 'resolved', ai_response = ? WHERE id = ?",
            (response_text, email_id)
        )
        assistant.conn.commit()
        
        return jsonify({'success': True})
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("🚀 Starting AI Email Assistant Server...")
    print("📧 Processing sample emails...")
    
    # Process sample data on startup
    try:
        assistant.process_emails(use_sample_data=True)
        print("✅ Sample emails processed successfully!")
    except Exception as e:
        print(f"⚠️  Warning: Could not process sample emails: {e}")
    
    print("🌐 Server running at: http://localhost:5000")
    print("📊 Dashboard available at: http://localhost:5000")
    
    app.run(debug=True, host='0.0.0.0', port=5000)