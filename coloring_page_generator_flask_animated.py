from flask import Flask, request, jsonify, send_file, render_template_string
import os, uuid, cv2, numpy as np
from werkzeug.utils import secure_filename
from PIL import Image

UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png','jpg','jpeg','bmp','webp'}

app = Flask(__name__)
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.secret_key = 'secret_key_here'

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.',1)[1].lower() in ALLOWED_EXTENSIONS

def convert_to_sketch(image_bgr):
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    invert = cv2.bitwise_not(gray)
    blur = cv2.GaussianBlur(invert,(21,21),0)
    inverted_blur = cv2.bitwise_not(blur)
    sketch = cv2.divide(gray,inverted_blur,scale=256.0)
    sketch = cv2.normalize(sketch,None,0,255,cv2.NORM_MINMAX)
    pil = Image.fromarray(sketch)
    return pil.convert('L')

INDEX_HTML = """<!doctype html>
<html lang='en'>
<head>
<meta charset='utf-8'>
<title>🎨 Coloring Page Generator</title>
<meta name='viewport' content='width=device-width, initial-scale=1'>
<style>
body { font-family:'Poppins'; background: linear-gradient(135deg,#89f7fe,#66a6ff); display:flex; flex-direction:column; align-items:center; justify-content:center; height:100vh; margin:0; }
.container { background: rgba(255,255,255,0.9); border-radius:20px; box-shadow:0 8px 20px rgba(0,0,0,0.2); padding:40px; text-align:center; animation: fadeIn 1s ease-in-out; }
@keyframes fadeIn { from {opacity:0; transform:scale(0.9);} to {opacity:1; transform:scale(1);} }
button { background: linear-gradient(135deg,#66a6ff,#89f7fe); border:none; border-radius:10px; color:white; padding:10px 20px; font-size:16px; cursor:pointer; transition:0.3s; }
button:hover { transform: scale(1.05); box-shadow:0 4px 10px rgba(0,0,0,0.2); }
input[type=file] { padding:10px; border:2px dashed #66a6ff; border-radius:10px; background-color:#f0f8ff; cursor:pointer; transition:0.3s; }
input[type=file]:hover { background-color:#e6f2ff; }
img { max-width:100%; margin-top:20px; border-radius:10px; box-shadow:0 4px 10px rgba(0,0,0,0.2); animation: popIn 1s ease; }
@keyframes popIn { from { transform: scale(0.8); opacity:0;} to { transform: scale(1); opacity:1;} }
#downloadBtn { display:none; margin-top:15px; }
</style>
</head>
<body>
<div class='container'>
<h1>🎨 Coloring Page Generator</h1>
<p>Upload a colored image and get a black & white outline for coloring!</p>
<input type='file' id='fileInput' accept='image/*'><br><br>
<button id='uploadBtn'>✨ Convert Now</button>
<br>
<img id='resultImg' src='' style='display:none;'>
<a id='downloadBtn' href='' download><button>⬇️ Download Result</button></a>
</div>
<script>
document.getElementById('uploadBtn').addEventListener('click',()=>{
    const fileInput = document.getElementById('fileInput');
    if(!fileInput.files[0]){ alert('Select an image first!'); return; }
    const formData = new FormData();
    formData.append('file', fileInput.files[0]);
    fetch('/upload_ajax',{ method:'POST', body:formData })
    .then(r=>r.json())
    .then(data=>{
        if(data.status==='success'){
            const img = document.getElementById('resultImg');
            img.src = data.url;
            img.style.display = 'block';

            const dl = document.getElementById('downloadBtn');
            dl.href = data.url;
            dl.style.display='inline-block';
        } else { 
            alert(data.message); 
            document.getElementById('downloadBtn').style.display='none';
        }
    }).catch(err=>{
        alert('Upload failed: '+err);
        document.getElementById('downloadBtn').style.display='none';
    });
});
</script>
</body>
</html>"""

@app.route('/')
def index():
    return render_template_string(INDEX_HTML)

@app.route('/upload_ajax', methods=['POST'])
def upload_ajax():
    if 'file' not in request.files:
        return jsonify({'status':'error','message':'No file uploaded'})
    file = request.files['file']
    if file.filename == '':
        return jsonify({'status':'error','message':'No selected file'})
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        unique_name = f"{uuid.uuid4().hex}_{filename}"
        save_path = os.path.join(UPLOAD_FOLDER, unique_name)
        file.save(save_path)
        img_bgr = cv2.imdecode(np.fromfile(save_path,dtype=np.uint8), cv2.IMREAD_COLOR)
        if img_bgr is None:
            pil_img = Image.open(save_path).convert('RGB')
            img_bgr = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
        sketch_pil = convert_to_sketch(img_bgr)
        out_name = f"sketch_{uuid.uuid4().hex}.png"
        out_path = os.path.join(UPLOAD_FOLDER,out_name)
        sketch_pil.save(out_path,'PNG')
        return jsonify({'status':'success','url': f'/uploads/{out_name}'})
    return jsonify({'status':'error','message':'Invalid file type'})

@app.route('/uploads/<path:filename>')
def serve_file(filename):
    path = os.path.join(UPLOAD_FOLDER,filename)
    return send_file(path,mimetype='image/png')

if __name__=='__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
