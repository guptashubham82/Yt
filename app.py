import os
from flask import Flask, render_template_string, request, redirect, abort
from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError

app = Flask(__name__)

# --- Configuration for yt-dlp (UPDATED) ---
# We now allow yt-dlp to merge separate streams (video-only + audio-only)
YDL_OPTIONS = {
    'format': 'best',                     # Use 'best' to ensure yt-dlp selects the highest quality overall (often requiring merging)
    'skip_download': True,                # CRITICAL: Do not download to the server's disk
    'force_generic_extractor': True,      # Ensure compatibility
    'quiet': True,                        # Suppress console output for cleaner logs
    'merge_output_format': 'mp4',         # Specify the desired container format for the merged stream (requires FFmpeg)
    'postprocessors': [{
        'key': 'FFmpegMetadata',          # Post-processor for merging
    }],
}

# HTML Template embedded directly for simplicity (for single-file solution)
HOME_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Video Stream Generator (Railway Ready)</title>
    <!-- Load Tailwind CSS -->
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
    <style>
        body { font-family: 'Inter', sans-serif; background-color: #1e1e1e; color: #f0f0f0; }
        .bg-white { background-color: #2a2a2a; }
        .shadow-xl { box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.3), 0 4px 6px -2px rgba(0, 0, 0, 0.15); }
        .text-gray-700 { color: #d1d5db; }
        .border-gray-100 { border-color: #3f3f46; }
        .bg-blue-50 { background-color: #3b82f620; }
        .border-blue-400 { border-color: #60a5fa; }
        .text-blue-800 { color: #93c5fd; }
        .focus\:ring-red-500:focus { border-color: #ef4444; ring-color: #ef4444; }
        input { background-color: #1a1a1a; color: #f0f0f0; border: 1px solid #4b5563; }
    </style>
</head>
<body class="min-h-screen p-4 sm:p-8 flex items-start justify-center">

    <div class="max-w-xl w-full mx-auto bg-white shadow-xl rounded-2xl p-6 md:p-10 border border-gray-100 mt-10">
        
        <h1 class="text-3xl font-bold text-center text-red-600 mb-6 flex items-center justify-center">
            <svg class="w-8 h-8 mr-2" fill="currentColor" viewBox="0 0 20 20" xmlns="http://www.w3.org/2000/svg"><path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM9.555 7.168A1 1 0 008 8v4a1 1 0 001.555.832l3-2a1 1 0 000-1.664l-3-2z" clip-rule="evenodd"></path></svg>
            Stream Link Generator
        </h1>

        <div class="bg-blue-50 border-l-4 border-blue-400 text-blue-800 p-4 mb-6 rounded-lg">
            <p class="font-semibold">Deployment Ready</p>
            <p class="text-sm mt-1">
                This Flask application uses `yt-dlp` to fetch the direct streaming URL and redirects your browser to it, saving your server's bandwidth.
            </p>
        </div>

        <form method="POST" action="/get_stream" class="space-y-4">
            <label for="videoUrl" class="block text-sm font-medium text-gray-700">Enter YouTube URL</label>
            <div class="flex flex-col sm:flex-row gap-3">
                <input type="url" name="url" placeholder="e.g., https://www.youtube.com/watch?v=..." required 
                       class="flex-1 p-3 border rounded-lg focus:ring-red-500 focus:border-red-500 shadow-sm">
                <button type="submit"
                        class="px-6 py-3 bg-red-600 text-white font-semibold rounded-lg shadow-md hover:bg-red-700 transition duration-150 ease-in-out disabled:opacity-50 flex items-center justify-center">
                    Get Direct Stream
                </button>
            </div>
        </form>

        {% if error %}
        <div class="mt-6 bg-red-50 border-l-4 border-red-400 text-red-800 p-4 rounded-lg">
            <p class="font-semibold">Error:</p>
            <p class="text-sm mt-1">{{ error }}</p>
        </div>
        {% endif %}

    </div>
</body>
</html>
"""

@app.route('/', methods=['GET'])
def index():
    """Displays the main submission form."""
    return render_template_string(HOME_TEMPLATE)

@app.route('/get_stream', methods=['POST'])
def get_stream():
    """
    Handles the form submission, uses yt-dlp to get the stream URL,
    and redirects the user's browser to the direct URL.
    This bypasses downloading the file to the server.
    """
    url = request.form.get('url')
    if not url:
        return render_template_string(HOME_TEMPLATE, error="Please provide a video URL."), 400

    try:
        # 1. Use YoutubeDL to extract video information
        with YoutubeDL(YDL_OPTIONS) as ydl:
            # Setting download=False means it only extracts the stream info.
            info_dict = ydl.extract_info(url, download=False) 

            # 2. Get the direct URL of the best available stream
            # For merged streams (video + audio), yt-dlp places the stream URL 
            # in the 'url' key of the final info_dict after processing.
            stream_url = info_dict.get('url') 
            
            # Fallback for simpler, non-merged formats if 'url' is somehow missing
            if not stream_url and info_dict.get('formats'):
                 stream_url = info_dict['formats'][-1].get('url')

            if not stream_url:
                # If the merging failed or no suitable single stream was found
                return render_template_string(HOME_TEMPLATE, error="Could not find a stream URL even after merging attempts. The video may be highly protected or unavailable."), 500

            # 3. CRITICAL STEP: Redirect the user's browser
            return redirect(stream_url, code=302)

    except DownloadError as e:
        error_message = f"Video Error: The URL is invalid, restricted, or the video is unavailable. ({str(e)})"
        return render_template_string(HOME_TEMPLATE, error=error_message), 500
    except Exception as e:
        error_message = f"An unexpected server error occurred: {str(e)}"
        return render_template_string(HOME_TEMPLATE, error=error_message), 500

if __name__ == '__main__':
    # Railway sets the port environment variable
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)