import os
from flask import Flask, render_template_string, request, redirect, abort
from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError

app = Flask(__name__)

# --- Base Configuration for yt-dlp (DYNAMIC) ---
BASE_YDL_OPTIONS = {
    'skip_download': True,
    'force_generic_extractor': True,
    'quiet': True,
}

# HTML Template embedded directly for simplicity (for single-file solution)
HOME_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Video Stream Generator (Railway Ready)</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
    <style>
        body { font-family: 'Inter', sans-serif; background-color: #1e1e1e; color: #f0f0f0; }
        .bg-white { background-color: #2a2a2a; }
        .shadow-xl { box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.3), 0 4px 6px -2px rgba(0, 4, 0, 0.15); }
        .text-gray-700 { color: #d1d5db; }
        .border-gray-100 { border-color: #3f3f46; }
        .bg-blue-50 { background-color: #3b82f620; }
        .border-blue-400 { border-color: #60a5fa; }
        .text-blue-800 { color: #93c5fd; }
        .focus\:ring-red-500:focus { border-color: #ef4444; ring-color: #ef4444; }
        input[type="url"], select, input[type="radio"] + label { background-color: #1a1a1a; color: #f0f0f0; border: 1px solid #4b5563; }
        input[type="radio"]:checked + label { background-color: #ef4444; border-color: #ef4444; color: white; }
        input[type="radio"] { display: none; }
    </style>
    <script>
        // Simple script to toggle audio bitrate visibility based on format selection
        function toggleAudioOptions() {
            const format = document.querySelector('input[name="output_format"]:checked').value;
            const bitrateDiv = document.getElementById('audio_bitrate_div');
            const videoQualityDiv = document.getElementById('video_quality_div');

            if (format === 'mp3') {
                bitrateDiv.style.display = 'block';
                videoQualityDiv.style.display = 'none';
            } else {
                bitrateDiv.style.display = 'none';
                videoQualityDiv.style.display = 'block';
            }
        }
        document.addEventListener('DOMContentLoaded', () => {
            document.querySelectorAll('input[name="output_format"]').forEach(radio => {
                radio.addEventListener('change', toggleAudioOptions);
            });
            // Initial call to set correct state
            toggleAudioOptions();
        });
    </script>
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
            <p class="text-xs mt-2 font-mono">
                Note: For Playlists, it will only generate a stream link for the **first video**.
            </p>
        </div>

        <form method="POST" action="/get_stream" class="space-y-6">
            
            <div>
                <label class="block text-sm font-medium text-gray-700 mb-2">Content Type</label>
                <div class="flex space-x-4">
                    <input type="radio" id="type_video" name="content_type" value="video" checked>
                    <label for="type_video" class="flex-1 text-center cursor-pointer p-2 rounded-lg transition-colors border">Single Video</label>

                    <input type="radio" id="type_playlist" name="content_type" value="playlist">
                    <label for="type_playlist" class="flex-1 text-center cursor-pointer p-2 rounded-lg transition-colors border">Playlist</label>
                </div>
            </div>

            <div>
                <label class="block text-sm font-medium text-gray-700 mb-2">Output Format</label>
                <div class="flex space-x-4">
                    <input type="radio" id="format_mp4" name="output_format" value="mp4" checked>
                    <label for="format_mp4" class="flex-1 text-center cursor-pointer p-2 rounded-lg transition-colors border">Video (MP4)</label>

                    <input type="radio" id="format_mp3" name="output_format" value="mp3">
                    <label for="format_mp3" class="flex-1 text-center cursor-pointer p-2 rounded-lg transition-colors border">Audio (MP3)</label>
                </div>
            </div>

            <div id="video_quality_div">
                <label for="quality" class="block text-sm font-medium text-gray-700 mb-2">Video Quality</label>
                <select id="quality" name="quality" class="w-full p-3 border rounded-lg focus:ring-red-500 focus:border-red-500 shadow-sm">
                    <option value="best" selected>Highest Available (Default)</option>
                    <option value="1080p">1080p (FHD)</option>
                    <option value="720p">720p (HD)</option>
                    <option value="480p">480p (SD)</option>
                </select>
            </div>
            
            <div id="audio_bitrate_div" style="display: none;">
                <label for="audio_bitrate" class="block text-sm font-medium text-gray-700 mb-2">Audio Bitrate (MP3)</label>
                <select id="audio_bitrate" name="audio_bitrate" class="w-full p-3 border rounded-lg focus:ring-red-500 focus:border-red-500 shadow-sm">
                    <option value="0" selected>Best Audio Quality (Default)</option>
                    <option value="9">192k (Good)</option>
                    <option value="6">256k (High)</option>
                    <option value="3">320k (Highest)</option>
                </select>
                <p class="text-xs text-gray-500 mt-1">Lower number = higher quality MP3.</p>
            </div>

            <div>
                <label for="reliability" class="block text-sm font-medium text-gray-700 mb-2">Stream Reliability</label>
                <select id="reliability" name="reliability" class="w-full p-3 border rounded-lg focus:ring-red-500 focus:border-red-500 shadow-sm">
                    <option value="fastest" selected>Fastest Stream (Shorter expiry)</option>
                    <option value="reliable">Reliable Stream (Longer expiry, use if streams break)</option>
                </select>
                <p class="text-xs text-gray-500 mt-1">Select "Reliable" if the stream link expires too quickly.</p>
            </div>

            <div>
                <label for="subtitles" class="block text-sm font-medium text-gray-700 mb-2">Subtitles</label>
                <select id="subtitles" name="subtitles" class="w-full p-3 border rounded-lg focus:ring-red-500 focus:border-red-500 shadow-sm">
                    <option value="none" selected>None / Default</option>
                    <option value="best">Best Auto-Translated/Available Subtitles</option>
                </select>
                <p class="text-xs text-gray-500 mt-1">Attempts to include available subtitles in the metadata.</p>
            </div>


            <label for="videoUrl" class="block text-sm font-medium text-gray-700 pt-2">Enter YouTube URL</label>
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

def build_ydl_options(content_type, quality, output_format, audio_bitrate, reliability, subtitles):
    """
    Dynamically constructs the yt-dlp options dictionary based on user input.
    """
    ydl_options = BASE_YDL_OPTIONS.copy()
    
    # --- 1. Audio/Video Format and Quality ---
    if output_format == 'mp3':
        ydl_options['format'] = 'bestaudio'
        ydl_options['extract_audio'] = True
        ydl_options['audio_format'] = 'mp3'
        ydl_options['audio_quality'] = audio_bitrate # 0=best, 10=worst
    
    else: # Video (MP4)
        ydl_options['merge_output_format'] = 'mp4'
        ydl_options['postprocessors'] = [{'key': 'FFmpegMetadata'}]

        # Define the format string based on selected quality
        if quality == 'best':
            ydl_options['format'] = 'bestvideo+bestaudio/best'
        elif quality == '1080p':
            ydl_options['format'] = 'bestvideo[height<=1080]+bestaudio/best[height<=1080]'
        elif quality == '720p':
            ydl_options['format'] = 'bestvideo[height<=720]+bestaudio/best[height<=720]'
        elif quality == '480p':
            ydl_options['format'] = 'bestvideo[height<=480]+bestaudio/best[height<=480]'

    # --- 2. Stream Reliability (URL Signing) ---
    if reliability == 'reliable':
        # yt-dlp tries to use the rate-limited format to get a longer-lived URL
        # For stream redirects, this can sometimes help with signature expiry.
        ydl_options['ratelimit'] = 1000000 

    # --- 3. Subtitles ---
    if subtitles == 'best':
        # Tells yt-dlp to extract subtitles (which will appear in info_dict)
        ydl_options['writesubtitles'] = True 
        ydl_options['writeautomaticsub'] = True # Include auto-generated subs
        ydl_options['subtitleslangs'] = ['en', 'a.en', 'best'] # Try to get English or best available
    
    # --- 4. Content Type (Playlist) ---
    if content_type == 'playlist':
        # Only extract the first item's info for a single redirect URL.
        ydl_options['playlist_items'] = '1'
        ydl_options['flat_playlist'] = False 
    
    return ydl_options


@app.route('/', methods=['GET'])
def index():
    """Displays the main submission form."""
    return render_template_string(HOME_TEMPLATE)

@app.route('/get_stream', methods=['POST'])
def get_stream():
    """
    Handles the form submission, uses yt-dlp to get the stream URL,
    and redirects the user's browser to the direct URL.
    """
    url = request.form.get('url')
    content_type = request.form.get('content_type')
    quality = request.form.get('quality')
    output_format = request.form.get('output_format')
    audio_bitrate = request.form.get('audio_bitrate', '0')
    reliability = request.form.get('reliability') # New
    subtitles = request.form.get('subtitles') # New
    
    if not url:
        return render_template_string(HOME_TEMPLATE, error="Please provide a video URL."), 400

    ydl_options = build_ydl_options(content_type, quality, output_format, audio_bitrate, reliability, subtitles)

    try:
        # 1. Use YoutubeDL to extract video information
        with YoutubeDL(ydl_options) as ydl:
            info_dict = ydl.extract_info(url, download=False) 

            # Handle Playlists
            if content_type == 'playlist':
                if 'entries' in info_dict and info_dict['entries']:
                    info_dict = info_dict['entries'][0]
                else:
                     return render_template_string(HOME_TEMPLATE, error="Playlist extraction failed or playlist is empty."), 500
            
            # 2. Get the direct URL
            stream_url = info_dict.get('url') 
            
            if not stream_url and info_dict.get('formats'):
                 stream_url = info_dict['formats'][-1].get('url')

            if not stream_url:
                error_message = f"Could not find a direct stream URL. The content may require a login, or a single stream URL is not available for the selected options."
                return render_template_string(HOME_TEMPLATE, error=error_message), 500

            # 3. CRITICAL STEP: Redirect the user's browser
            return redirect(stream_url, code=302)

    except DownloadError as e:
        error_message = f"Video Error: The URL is invalid, restricted, or the video is unavailable. ({str(e).splitlines()[0]})"
        return render_template_string(HOME_TEMPLATE, error=error_message), 500
    except Exception as e:
        error_message = f"An unexpected server error occurred: {str(e)}"
        return render_template_string(HOME_TEMPLATE, error=error_message), 500

if __name__ == '__main__':
    # Railway sets the port environment variable
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
