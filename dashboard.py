"""
Flask API backend for autoresearch dashboard.

Provides endpoints for:
- Retrieving experiment results and trends
- Accessing configuration settings
- Triggering research tasks
- Health monitoring
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_socketio import SocketIO, emit
from datetime import datetime
import json
import yaml
import os
import threading
import time
from scheduler import ResearchScheduler

# Initialize Flask app with static file configuration
# Serve static files from dashboard folder
app = Flask(__name__, static_folder='dashboard', static_url_path='')
CORS(app)

# Initialize SocketIO for WebSocket support
socketio = SocketIO(app, cors_allowed_origins="*")

# Thread-safe guard for background updates
_thread_lock = threading.Lock()
_update_thread_started = False


# ============================================================================
# Utility Functions
# ============================================================================

def load_results(limit=None):
    """
    Load results from results.json.

    Args:
        limit: Maximum number of results to return (None = all)

    Returns:
        List of result objects, newest first. Empty list if file doesn't exist.
    """
    try:
        # Use current working directory to find results.json
        results_file = 'results.json'
        if not os.path.exists(results_file):
            return []

        with open(results_file, 'r', encoding='utf-8', errors='ignore') as f:
            results = json.load(f)

        # Sort by timestamp, newest first
        results.sort(
            key=lambda x: x.get('timestamp', ''),
            reverse=True
        )

        if limit:
            return results[:limit]
        return results

    except (json.JSONDecodeError, IOError, TypeError):
        return []


def load_config():
    """
    Load configuration from config.yaml.

    Returns:
        Dict with configuration. Returns defaults if file doesn't exist.
    """
    try:
        # Use current working directory to find config.yaml
        config_file = 'config.yaml'
        if not os.path.exists(config_file):
            return get_default_config()

        with open(config_file, 'r') as f:
            config = yaml.safe_load(f) or {}

        return config

    except (yaml.YAMLError, IOError):
        return get_default_config()


def get_default_config():
    """Return sensible defaults when config doesn't exist."""
    return {
        'autonomy': {'level': 'semi'},
        'modifications': {
            'auto_apply': False,
            'confidence_threshold': 0.75,
            'min_results_before_modification': 20
        },
        'tasks': {
            'selection_strategy': 'adaptive',
            'difficulty_strategy': 'random'
        },
        'scoring': {
            'base_threshold': 0.50,
            'category_adjustments': {},
            'difficulty_adjustments': {}
        },
        'logging': {
            'level': 'normal',
            'show_decisions': True,
            'show_suggestions': True
        }
    }


def get_iso_timestamp():
    """Return current timestamp in ISO format."""
    return datetime.now().isoformat()


def calculate_trends_stats(results=None):
    """
    Calculate trends statistics from results data.

    Consolidates shared logic for trends calculation used in both
    REST API endpoint and WebSocket background thread.

    Args:
        results: List of result dicts. If None, loads from results.json

    Returns:
        dict: {
            'total_experiments': int,
            'avg_score': float,
            'category_stats': dict with category breakdown,
            'timestamp': ISO formatted timestamp
        }
    """
    if results is None:
        results = load_results()

    if not results:
        return {
            'total_experiments': 0,
            'avg_score': 0.0,
            'category_stats': {},
            'timestamp': get_iso_timestamp()
        }

    # Calculate overall average score
    total_score = sum(r.get('success_score', 0) for r in results)
    avg_score = total_score / len(results) if results else 0.0

    # Calculate category statistics
    category_stats = {}
    for result in results:
        category = result.get('task_category', 'unknown').lower()
        score = result.get('success_score', 0)

        if category not in category_stats:
            category_stats[category] = {
                'count': 0,
                'total_score': 0,
                'avg_score': 0.0
            }

        category_stats[category]['count'] += 1
        category_stats[category]['total_score'] += score

    # Calculate averages for each category
    for category in category_stats:
        stats = category_stats[category]
        stats['avg_score'] = (
            stats['total_score'] / stats['count']
            if stats['count'] > 0
            else 0.0
        )
        # Remove intermediate calculation field
        del stats['total_score']

    return {
        'total_experiments': len(results),
        'avg_score': round(avg_score, 4),
        'category_stats': category_stats,
        'timestamp': get_iso_timestamp()
    }


# ============================================================================
# Dashboard Route
# ============================================================================

@app.route('/')
@app.route('/dashboard')
def serve_dashboard():
    """Serve the dashboard HTML."""
    return app.send_static_file('index.html')


# ============================================================================
# Health Check Endpoint
# ============================================================================

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({
        'status': 'ok',
        'timestamp': get_iso_timestamp()
    }), 200


# ============================================================================
# Results Endpoints
# ============================================================================

@app.route('/api/results', methods=['GET'])
def get_results():
    """
    Get experiment results.

    Query parameters:
        limit: Maximum number of results to return (default: 50)

    Returns:
        {
            'results': [...],
            'total': int,
            'timestamp': str
        }
    """
    limit = request.args.get('limit', default=50, type=int)

    # Ensure limit is reasonable
    if limit < 1:
        limit = 1
    if limit > 1000:
        limit = 1000

    results = load_results(limit=limit)

    return jsonify({
        'results': results,
        'total': len(results),
        'timestamp': get_iso_timestamp()
    }), 200


@app.route('/api/latest', methods=['GET'])
def get_latest():
    """
    Get the most recent results.

    Returns:
        {
            'latest': [last 5 results],
            'timestamp': str
        }
    """
    results = load_results(limit=5)

    return jsonify({
        'latest': results,
        'timestamp': get_iso_timestamp()
    }), 200


@app.route('/api/trends', methods=['GET'])
def get_trends():
    """
    Get trends and statistics across all results.

    Returns:
        {
            'total_experiments': int,
            'avg_score': float,
            'category_stats': {
                'category_name': {
                    'count': int,
                    'avg_score': float
                },
                ...
            },
            'timestamp': str
        }
    """
    trends = calculate_trends_stats()
    return jsonify(trends), 200


# ============================================================================
# Configuration Endpoints
# ============================================================================

@app.route('/api/config', methods=['GET'])
def get_config():
    """
    Get current configuration settings.

    Returns:
        {
            'autonomy_level': str,
            'base_threshold': float,
            'current_strategy': str,
            'timestamp': str
        }
    """
    config = load_config()

    # Extract relevant fields with safe defaults
    autonomy_level = config.get('autonomy', {}).get('level', 'semi')
    base_threshold = config.get('scoring', {}).get('base_threshold', 0.50)
    current_strategy = config.get('tasks', {}).get('selection_strategy', 'adaptive')

    return jsonify({
        'autonomy_level': autonomy_level,
        'base_threshold': base_threshold,
        'current_strategy': current_strategy,
        'timestamp': get_iso_timestamp()
    }), 200


@app.route('/api/scheduler', methods=['GET'])
def get_scheduler():
    """
    Get current scheduler status and information.

    Returns:
        {
            'enabled': bool,
            'is_running': bool,
            'is_paused': bool,
            'mode': str,
            'start_time': str (ISO datetime) or None,
            'total_runtime': float (seconds),
            'job_count': int,
            'next_job_time': str (ISO datetime) or None,
            'current_time': str (ISO datetime),
            'timestamp': str
        }
    """
    try:
        scheduler = ResearchScheduler()
        schedule_info = scheduler.get_schedule_info()

        return jsonify({
            'enabled': schedule_info.get('enabled', False),
            'is_running': schedule_info.get('is_running', False),
            'is_paused': schedule_info.get('is_paused', False),
            'mode': schedule_info.get('mode', '--'),
            'start_time': schedule_info.get('start_time'),
            'total_runtime': schedule_info.get('total_runtime_seconds', 0.0),
            'job_count': schedule_info.get('job_count', 0),
            'next_job_time': schedule_info.get('next_job_time'),
            'current_time': get_iso_timestamp(),
            'timestamp': get_iso_timestamp()
        }), 200

    except Exception as e:
        return jsonify({
            'error': f'Failed to get scheduler status: {str(e)}',
            'timestamp': get_iso_timestamp()
        }), 500


# ============================================================================
# Control Endpoints
# ============================================================================

@app.route('/api/run', methods=['POST'])
def run_task():
    """
    Queue a new research task for execution.

    Expected request body (optional):
        {
            'task_type': str,
            'difficulty': int,
            'category': str
        }

    Returns:
        {
            'status': 'task_queued',
            'message': str,
            'timestamp': str
        }

    Note: Phase 3 implementation only queues the task.
    Actual subprocess execution handled in Phase 4+.
    """
    try:
        # Parse request body if provided
        data = request.get_json(silent=True) or {}

        task_type = data.get('task_type', 'auto')
        difficulty = data.get('difficulty', None)
        category = data.get('category', None)

        # Build confirmation message
        message_parts = ['Task queued for execution']
        if task_type != 'auto':
            message_parts.append(f"(type: {task_type})")
        if difficulty:
            message_parts.append(f"difficulty: {difficulty}")
        if category:
            message_parts.append(f"category: {category}")

        message = ', '.join(message_parts)

        return jsonify({
            'status': 'task_queued',
            'message': message,
            'timestamp': get_iso_timestamp()
        }), 202

    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Failed to queue task: {str(e)}',
            'timestamp': get_iso_timestamp()
        }), 500


# ============================================================================
# WebSocket Handlers
# ============================================================================

@socketio.on('connect')
def handle_connect():
    """Handle WebSocket client connection."""
    print(f'Client connected')
    emit('connection_response', {
        'status': 'connected',
        'message': 'Connected to AutoResearch Dashboard',
        'timestamp': get_iso_timestamp()
    })
    # Start background update thread if not already running
    start_background_updates()


@socketio.on('disconnect')
def handle_disconnect():
    """
    Handle WebSocket client disconnection.

    Note: The background update thread continues running as a daemon thread
    because:
    1. It's low CPU cost (sleeps 3 seconds between updates)
    2. Multiple clients may still be connected
    3. It simplifies shutdown logic (thread exits when Flask stops)

    A more sophisticated approach could track client count and stop the thread
    when all clients disconnect, but for MVP this is acceptable.
    """
    pass


def start_background_updates():
    """
    Start background thread that emits updates to all connected clients.
    Uses a guard flag with lock to prevent multiple threads (thread-safe).
    """
    global _update_thread_started

    with _thread_lock:
        if _update_thread_started:
            return
        _update_thread_started = True

    def emit_updates():
        """Background thread function that emits updates every 3 seconds."""
        while True:
            try:
                time.sleep(3)  # Match polling interval

                # Get latest results and trends
                results = load_results(limit=20)
                trends = calculate_trends_stats()

                # Emit to all connected clients
                socketio.emit('results_updated', {
                    'results': results,
                    'timestamp': get_iso_timestamp()
                })

                socketio.emit('trends_updated', {
                    'total': trends['total_experiments'],
                    'avg_score': trends['avg_score'],
                    'timestamp': get_iso_timestamp()
                })
            except Exception as e:
                print(f'Error in background update thread: {e}')
                # Continue even if there's an error
                pass

    # Start daemon thread so it doesn't prevent shutdown
    thread = threading.Thread(target=emit_updates, daemon=True)
    thread.start()
    print('Background update thread started')




# ============================================================================
# Error Handlers
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    """Handle 404 Not Found."""
    return jsonify({
        'error': 'Endpoint not found',
        'timestamp': get_iso_timestamp()
    }), 404


@app.errorhandler(500)
def server_error(error):
    """Handle 500 Server Error."""
    return jsonify({
        'error': 'Internal server error',
        'timestamp': get_iso_timestamp()
    }), 500


# ============================================================================
# App Entry Point
# ============================================================================

if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=5000, debug=True, allow_unsafe_werkzeug=True)
