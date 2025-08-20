import streamlit as st
import os
import subprocess
import psutil
import yagmail
from twilio.rest import Client
import boto3
import time
import requests
import json
from langchain.agents import Tool, initialize_agent
from langchain_google_genai import ChatGoogleGenerativeAI
import base64
import cv2
import numpy as np
from PIL import Image
import io
from PIL import ImageDraw
from bs4 import BeautifulSoup
import google.generativeai as genai

# Configuration and Secrets Management
st.set_page_config(page_title="Command Center", layout="wide", page_icon="⚙️")

# Secrets management
TWILIO_SID = st.secrets["twilio"]["sid"]
TWILIO_TOKEN = st.secrets["twilio"]["token"]
TWILIO_NUMBER = st.secrets["twilio"]["number"]
GMAIL_USER = st.secrets["gmail"]["user"]
GMAIL_PASS = st.secrets["gmail"]["password"]
AWS_ACCESS = st.secrets["aws"]["access_key"]
AWS_SECRET = st.secrets["aws"]["secret_key"]
OPENAI_KEY = st.secrets["openai"]["api_key"]
GOOGLE_API_KEY = st.secrets["google"]["api_key"]

# Initialize AWS client (only if AWS credentials are provided)
try:
    if AWS_ACCESS != "your_aws_access_key_here" and AWS_SECRET != "your_aws_secret_key_here":
        ec2 = boto3.client('ec2', 
                          region_name=st.secrets.get("aws", {}).get("region", "ap-south-1"),
                          aws_access_key_id=AWS_ACCESS,
                          aws_secret_access_key=AWS_SECRET)
    else:
        ec2 = None
except:
    ec2 = None

# Initialize Twilio client
twilio_client = Client(TWILIO_SID, TWILIO_TOKEN)

# ==================== Helper Functions ====================
def execute_system_command(command):
    """Execute system commands and return output"""
    try:
        # Handle different OS commands
        if os.name == 'nt':  # Windows
            if command.startswith('ls'):
                command = command.replace('ls -la', 'dir')
                command = command.replace('ls', 'dir')
            elif command == 'date':
                command = 'date /t && time /t'
            elif command == 'df -h':
                command = 'wmic logicaldisk get size,freespace,caption'
            elif command == 'free -m':
                command = 'wmic OS get TotalVisibleMemorySize,FreePhysicalMemory /format:list'
            elif command == 'ps aux':
                command = 'tasklist'
        
        if os.name == 'nt' and ' && ' in command:
            # Handle compound commands on Windows
            commands = command.split(' && ')
            results = []
            for cmd in commands:
                result = subprocess.run(cmd.strip(), shell=True, capture_output=True, text=True, timeout=30)
                if result.returncode == 0:
                    results.append(result.stdout)
                else:
                    results.append(result.stderr)
            return '\n'.join(results)
        else:
            result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=30)
            if result.returncode == 0:
                return result.stdout
            return result.stderr
    except Exception as e:
        return f"Error: {str(e)}"

# ==================== App Sections ====================
def linux_automation():
    st.header("🐧 Linux & Docker Remote Management")
    
    # Connection Setup
    st.subheader("🔐 SSH Connection Setup")
    col1, col2 = st.columns(2)
    
    with col1:
        ip_address = st.text_input("IP Address:", value="192.168.19.34", placeholder="192.168.1.100")
        username = st.text_input("Username:", value="root", placeholder="root")
    
    with col2:
        password = st.text_input("Password:", type="password", placeholder="Enter password")
        port = st.number_input("SSH Port:", value=22, min_value=1, max_value=65535)
    
    if not ip_address or not username or not password:
        st.warning("⚠️ Please enter IP address, username, and password to connect to Linux server")
        return
    
    st.success(f"✅ Ready to connect to {username}@{ip_address}:{port}")
    
    # Linux Commands Menu
    st.subheader("🛠️ Linux Commands Menu")
    
    # Create a grid layout for commands
    col1, col2, col3 = st.columns(3)
    
    command_map = {
        "1": ("date", "Run date command"),
        "2": ("cal", "Run cal command"),
        "3": ("ls", "Run ls command"),
        "4": ("docker info", "Check Docker info"),
        "5": ("docker images", "Check Docker images"),
        "6": ("docker ps -a", "Check Docker ps"),
        "7": ("docker run -it --name os1 centos:8", "Launch CentOS 8 container"),
        "8": ("docker rm -f $(docker ps -aq)", "Delete all Docker containers"),
        "9": ("echo 'Test email from SSH script' | mail -s 'Test Email' pawan841509@gmail.com", "Send email"),
        "10": ("echo 'SMS sent (mock)'", "Send SMS (mock)"),
        "11": ("mpg123 /root/music.mp3", "Play music"),
        "12": ("df -h", "Show disk usage"),
        "13": ("free -m", "Show RAM usage"),
        "14": ("lscpu", "Check CPU info"),
        "15": ("ps aux", "View running processes"),
        "16": ("mkdir /root/newdir", "Create new directory"),
        "17": ("rm -r /root/newdir", "Remove directory"),
        "18": ("touch /root/newfile.txt", "Create a file"),
        "19": ("nano /root/newfile.txt", "Edit file (nano)"),
        "20": ("reboot", "Reboot system"),
        "21": ("shutdown now", "Shutdown system"),
        "22": ("systemctl start httpd", "Start Apache server"),
        "23": ("systemctl stop httpd", "Stop Apache server"),
        "24": ("ifconfig", "Check network interfaces"),
        "25": ("who", "Check current users"),
        "26": ("hostname -I", "Display IP address"),
        "27": ("yum update -y", "Update OS (yum)"),
        "28": ("uptime", "Check system uptime")
    }
    
    # Display commands in columns
    commands_list = list(command_map.items())
    
    with col1:
        for i in range(0, len(commands_list), 3):
            if i < len(commands_list):
                cmd_id, (cmd, desc) = commands_list[i]
                if st.button(f"{cmd_id}. {desc}", key=f"cmd_{cmd_id}"):
                    execute_ssh_command(ip_address, username, password, port, cmd, desc)
    
    with col2:
        for i in range(1, len(commands_list), 3):
            if i < len(commands_list):
                cmd_id, (cmd, desc) = commands_list[i]
                if st.button(f"{cmd_id}. {desc}", key=f"cmd_{cmd_id}"):
                    execute_ssh_command(ip_address, username, password, port, cmd, desc)
    
    with col3:
        for i in range(2, len(commands_list), 3):
            if i < len(commands_list):
                cmd_id, (cmd, desc) = commands_list[i]
                if st.button(f"{cmd_id}. {desc}", key=f"cmd_{cmd_id}"):
                    execute_ssh_command(ip_address, username, password, port, cmd, desc)
    
    # Custom Command Section
    st.subheader("💻 Custom Command")
    custom_cmd = st.text_input("Enter custom Linux command:")
    if st.button("Execute Custom Command"):
        if custom_cmd:
            execute_ssh_command(ip_address, username, password, port, custom_cmd, "Custom Command")
        else:
            st.warning("Please enter a command")

def execute_ssh_command(ip_address, username, password, port, command, description):
    """Execute SSH command on remote Linux server"""
    try:
        import paramiko
        
        with st.spinner(f"Executing: {description}..."):
            # Create SSH client
            ssh = paramiko.SSHClient()
            ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            
            # Connect to server
            ssh.connect(ip_address, port=port, username=username, password=password, timeout=10)
            
            # Execute command
            stdin, stdout, stderr = ssh.exec_command(command, timeout=30)
            
            # Get output
            output = stdout.read().decode('utf-8')
            error = stderr.read().decode('utf-8')
            
            # Close connection
            ssh.close()
            
            # Display results
            st.success(f"✅ Command executed: {command}")
            
            if output:
                st.subheader("📤 Output:")
                st.code(output, language="bash")
            
            if error:
                st.subheader("❌ Error:")
                st.code(error, language="bash")
            
            if not output and not error:
                st.info("Command executed successfully (no output)")
                
    except ImportError:
        st.error("❌ paramiko library not installed. Install it with: pip install paramiko")
    except Exception as e:
        st.error(f"❌ SSH Error: {str(e)}")
        st.info("💡 Make sure the server is reachable and credentials are correct")

def aws_ec2_management():
    st.header("☁️ AWS EC2 Management")

    if ec2 is None:
        st.error("AWS credentials not configured! Check `.streamlit/secrets.toml`.")
        return

    # Maintain last launched instance id
    if 'last_instance_id' not in st.session_state:
        st.session_state.last_instance_id = None

    launch_col, list_col = st.columns(2)

    with launch_col:
        st.subheader("Launch Named Instance")
        instance_name = st.text_input("Instance Name", placeholder="e.g. my-app-server")
        launch_clicked = st.button("Launch EC2 Instance 🚀")

        if launch_clicked:
            try:
                response = ec2.run_instances(
                    ImageId=st.secrets.get("aws", {}).get("ami_id", "ami-0f58b397bc5c1f2e8"),
                    InstanceType=st.secrets.get("aws", {}).get("instance_type", "t3.micro"),
                    MinCount=1,
                    MaxCount=1,
                    KeyName=st.secrets.get("aws", {}).get("key_name", "menu"),
                    SecurityGroupIds=[st.secrets.get("aws", {}).get("security_group_id", "sg-0387a5136e46aaf24")],
                    TagSpecifications=[
                        {
                            'ResourceType': 'instance',
                            'Tags': [{'Key': 'Name', 'Value': instance_name or 'unnamed-instance'}]
                        }
                    ]
                )
                new_instance_id = response['Instances'][0]['InstanceId']
                st.session_state.last_instance_id = new_instance_id
                st.success(f"Launched: {instance_name or '(no name)'} | {new_instance_id}")
            except Exception as e:
                st.error(f"Error: {str(e)}")

    with list_col:
        st.subheader("S3 Buckets")
        if st.button("List S3 Buckets"):
            try:
                s3 = boto3.client('s3')
                response = s3.list_buckets()
                buckets = [bucket['Name'] for bucket in response.get('Buckets', [])]
                st.write(buckets)
            except Exception as e:
                st.error(f"Error: {str(e)}")

    st.divider()
    st.subheader("Terminate Instances")

    # Fetch running instances with names
    try:
        with st.spinner("Fetching running instances..."):
            reservations = ec2.describe_instances(
                Filters=[{'Name': 'instance-state-name', 'Values': ['pending', 'running', 'stopping', 'stopped']}]
            ).get('Reservations', [])

        instances = []
        for res in reservations:
            for inst in res.get('Instances', []):
                inst_id = inst.get('InstanceId')
                state = inst.get('State', {}).get('Name', 'unknown')
                name_tag = next((t['Value'] for t in inst.get('Tags', []) if t.get('Key') == 'Name'), '')
                display = f"{name_tag or '(no name)'} | {inst_id} | {state}"
                instances.append({
                    'id': inst_id,
                    'name': name_tag,
                    'state': state,
                    'display': display
                })

        if not instances:
            st.info("No instances found.")
            return

        # Only show terminable states
        terminable = [i for i in instances if i['state'] in {'pending', 'running', 'stopping', 'stopped'}]
        options = [i['display'] for i in terminable]

        selected = st.multiselect("Select instance(s) to terminate", options)
        confirm = st.checkbox("I confirm termination of the selected instance(s)")

        if st.button("Terminate Selected 🗑️"):
            if not selected:
                st.warning("Please select at least one instance.")
            elif not confirm:
                st.warning("Please confirm termination.")
            else:
                ids_to_terminate = [i['id'] for i in terminable if i['display'] in selected]
                try:
                    ec2.terminate_instances(InstanceIds=ids_to_terminate)
                    st.success(f"Termination initiated for: {', '.join(ids_to_terminate)}")
                except Exception as e:
                    st.error(f"Error: {str(e)}")
    except Exception as e:
        st.error(f"Error loading instances: {str(e)}")

def communication_tools():
    st.header("📞 Communication Tools")
    tab1, tab2, tab3, tab4 = st.tabs(["Phone Call", "SMS", "Email", "WhatsApp"])
    
    with tab1:
        st.subheader("Make Phone Call")
        phone_number = st.text_input("Enter phone number (+countrycode):")
        if st.button("Call Number"):
            try:
                call = twilio_client.calls.create(
                    to=phone_number,
                    from_=TWILIO_NUMBER,
                    url='http://demo.twilio.com/docs/voice.xml'
                )
                st.success(f"Call initiated! SID: {call.sid}")
            except Exception as e:
                st.error(f"Error: {str(e)}")
    
    with tab2:
        st.subheader("Send SMS")
        sms_number = st.text_input("Enter phone number for SMS:")
        sms_message = st.text_area("Message content:")
        if st.button("Send SMS"):
            try:
                message = twilio_client.messages.create(
                    body=sms_message,
                    from_=TWILIO_NUMBER,
                    to=sms_number
                )
                st.success(f"SMS sent! SID: {message.sid}")
            except Exception as e:
                st.error(f"Error: {str(e)}")
    
    with tab3:
        st.subheader("Send Email")
        email_address = st.text_input("Recipient email:")
        email_subject = st.text_input("Subject:")
        email_body = st.text_area("Email content:")
        if st.button("Send Email"):
            try:
                yag = yagmail.SMTP(GMAIL_USER, GMAIL_PASS)
                yag.send(
                    to=email_address,
                    subject=email_subject,
                    contents=email_body
                )
                st.success("Email sent successfully!")
            except Exception as e:
                st.error(f"Error: {str(e)}")
    
    with tab4:
        st.subheader("WhatsApp Bot")
        user_input = st.text_input("Enter your command:")
        if st.button("Send to WhatsApp"):
            try:
                os.environ["GOOGLE_API_KEY"] = GOOGLE_API_KEY
                
                def send_whatsapp(input_str):
                    try:
                        number, message = input_str.split("|", 1)
                        msg = twilio_client.messages.create(
                            body=message.strip(),
                            from_=f"whatsapp:{TWILIO_NUMBER}",
                            to=f"whatsapp:{number.strip()}"
                        )
                        return f"Message sent to {number.strip()}! SID: {msg.sid}"
                    except Exception as e:
                        return f"Error: {str(e)}"
                
                tools = [Tool(name="send_whatsapp", func=send_whatsapp, 
                             description="Send WhatsApp message: format +91XXXXXXXXXX|Your message")]
                
                llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0.3)
                agent = initialize_agent(tools, llm, agent="zero-shot-react-description")
                
                with st.spinner("Processing..."):
                    response = agent.run(user_input)
                st.success(response)
            except Exception as e:
                st.error(f"Error: {str(e)}")

def media_tools():
    st.header("🎥 Media Tools")
    tab1, tab2 = st.tabs(["Camera", "Video Recorder"])
    
    with tab1:
        st.subheader("Camera Capture")
        img_file = st.camera_input("Take a picture")
        
        if img_file:
            img = Image.open(img_file)
            st.image(img, caption="Captured Image", use_column_width=True)
            
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            byte_im = buf.getvalue()
            
            if st.download_button(
                label="Download Image",
                data=byte_im,
                file_name="captured_image.png",
                mime="image/png"
            ):
                st.success("Image downloaded!")
    
    with tab2:
        st.subheader("Video Recorder")
        st.warning("Video recording requires browser permissions and may not work in all environments")
        # Implement video recording using HTML component
        video_html = """
        <video id="video" width="640" height="480" autoplay></video>
        <button id="start">Start Recording</button>
        <button id="stop">Stop Recording</button>
        <script>
            const video = document.getElementById('video');
            const start = document.getElementById('start');
            const stop = document.getElementById('stop');
            let stream, recorder;
            
            start.addEventListener('click', async () => {
                stream = await navigator.mediaDevices.getUserMedia({video: true, audio: true});
                video.srcObject = stream;
                recorder = new MediaRecorder(stream);
                recorder.start();
            });
            
            stop.addEventListener('click', () => {
                recorder.stop();
                stream.getTracks().forEach(track => track.stop());
            });
        </script>
        """
        st.components.v1.html(video_html, height=600)

def python_tasks():
    st.header("🐍 Python Tasks")

    tabs = st.tabs([
        "Text Analyzer",
        "Image Tools",
        "RAM Reader",
        "WhatsApp (Twilio)",
        "Email (Gmail)",
        "SMS (Twilio)",
        "Phone Call (Twilio)",
        "Google Search",
        "Website Downloader",
        "Anon Email (Note)",
        "Tuple vs List",
        "Create Image",
        "Face Swap"
    ])

    with tabs[0]:
        st.subheader("Text Analyzer")
        text = st.text_area("Paste text", height=200, value="Hello world. Hello Streamlit! This is a sample text.")
        if st.button("Analyze Text"):
            import re
            words = re.findall(r"[\w']+", text.lower())
            total_words = len(words)
            unique_words = len(set(words))
            from collections import Counter
            top5 = Counter(words).most_common(5)
            st.metric("Total Words", total_words)
            st.metric("Unique Words", unique_words)
            st.write("Top words:", top5)

    with tabs[1]:
        st.subheader("Image Tools")
        img_up = st.file_uploader("Upload image", type=["png", "jpg", "jpeg"])
        if img_up:
            pil_img = Image.open(img_up).convert("RGB")
            col_a, col_b = st.columns(2)
            with col_a:
                st.image(pil_img, caption="Original", use_column_width=True)
            with col_b:
                np_img = np.array(pil_img)
                gray = cv2.cvtColor(np_img, cv2.COLOR_RGB2GRAY)
                st.image(gray, caption="Grayscale", use_column_width=True, clamp=True)
                buf = io.BytesIO()
                Image.fromarray(gray).save(buf, format="PNG")
                st.download_button("Download Grayscale", data=buf.getvalue(), file_name="grayscale.png", mime="image/png")

    with tabs[2]:
        st.subheader("Read the RAM using Python")
        vm = psutil.virtual_memory()
        st.metric("Total (GB)", f"{vm.total/1e9:.2f}")
        st.metric("Used (GB)", f"{(vm.total - vm.available)/1e9:.2f}")
        st.metric("Available (GB)", f"{vm.available/1e9:.2f}")
        st.metric("Usage (%)", f"{vm.percent}%")

    with tabs[3]:
        st.subheader("Send WhatsApp message using Python (Twilio)")
        wa_to = st.text_input("WhatsApp To (e.g. +91XXXXXXXXXX)")
        wa_msg = st.text_area("Message")
        if st.button("Send WhatsApp Message"):
            try:
                msg = twilio_client.messages.create(body=wa_msg, from_=f"whatsapp:{TWILIO_NUMBER}", to=f"whatsapp:{wa_to}")
                st.success(f"Sent! SID: {msg.sid}")
            except Exception as e:
                st.error(f"Error: {e}")
        st.caption("Note: Twilio WhatsApp requires sandbox/approved senders.")

    with tabs[4]:
        st.subheader("Send email using Python (Gmail SMTP)")
        to_email = st.text_input("Recipient Email")
        subject = st.text_input("Subject")
        body = st.text_area("Body")
        if st.button("Send Email (Gmail)"):
            try:
                yag = yagmail.SMTP(GMAIL_USER, GMAIL_PASS)
                yag.send(to=to_email, subject=subject, contents=body)
                st.success("Email sent!")
            except Exception as e:
                st.error(f"Error: {e}")

    with tabs[5]:
        st.subheader("Send SMS using Python (Twilio)")
        sms_to = st.text_input("Phone Number (e.g. +91XXXXXXXXXX)")
        sms_body = st.text_area("Message Body")
        if st.button("Send SMS"):
            try:
                message = twilio_client.messages.create(body=sms_body, from_=TWILIO_NUMBER, to=sms_to)
                st.success(f"SMS sent! SID: {message.sid}")
            except Exception as e:
                st.error(f"Error: {e}")

    with tabs[6]:
        st.subheader("Make a phone call using Python (Twilio)")
        call_to = st.text_input("Call To (e.g. +91XXXXXXXXXX)")
        if st.button("Make Call"):
            try:
                call = twilio_client.calls.create(to=call_to, from_=TWILIO_NUMBER, url='http://demo.twilio.com/docs/voice.xml')
                st.success(f"Call initiated! SID: {call.sid}")
            except Exception as e:
                st.error(f"Error: {e}")

    with tabs[7]:
        st.subheader("Search on Google using Python and get the output (DuckDuckGo demo)")
        q = st.text_input("Query", value="Pawan Kumar Linux World")
        limit = st.slider("Results", 1, 10, 5)
        if st.button("Search"):
            try:
                headers = {"User-Agent": "Mozilla/5.0"}
                r = requests.get("https://duckduckgo.com/html/", params={"q": q}, headers=headers, timeout=10)
                soup = BeautifulSoup(r.text, "html.parser")
                items = []
                for a in soup.select("a.result__a"):
                    title = a.get_text(strip=True)
                    link = a.get("href")
                    items.append({"title": title, "link": link})
                    if len(items) >= limit:
                        break
                st.write(items)
            except Exception as e:
                st.error(f"Error: {e}")

    with tabs[8]:
        st.subheader("Go on a website and download the entire data (simple crawler)")
        start_url = st.text_input("Start URL", value="https://example.com")
        max_pages = st.number_input("Max pages", min_value=1, max_value=200, value=10)
        same_domain = st.checkbox("Stay on same domain", value=True)
        if st.button("Crawl & Download ZIP"):
            try:
                from urllib.parse import urljoin, urlparse
                visited = set()
                to_visit = [start_url]
                domain = urlparse(start_url).netloc
                files = {}
                headers = {"User-Agent": "Mozilla/5.0"}
                while to_visit and len(visited) < int(max_pages):
                    url = to_visit.pop(0)
                    if url in visited:
                        continue
                    if same_domain and urlparse(url).netloc != domain:
                        continue
                    try:
                        resp = requests.get(url, headers=headers, timeout=10)
                        visited.add(url)
                        soup = BeautifulSoup(resp.text, "html.parser")
                        # save html and text
                        safe_name = url.replace('://','_').replace('/','_')
                        files[f"{safe_name}.html"] = resp.text
                        files[f"{safe_name}.txt"] = soup.get_text(separator=" ", strip=True)
                        for a in soup.find_all('a', href=True):
                            nxt = urljoin(url, a['href'])
                            if nxt.startswith('http') and nxt not in visited and nxt not in to_visit:
                                to_visit.append(nxt)
                    except Exception:
                        continue
                import zipfile
                zip_buf = io.BytesIO()
                with zipfile.ZipFile(zip_buf, 'w', zipfile.ZIP_DEFLATED) as zf:
                    for name, content in files.items():
                        zf.writestr(name, content)
                st.download_button("Download ZIP", data=zip_buf.getvalue(), file_name="website_data.zip", mime="application/zip")
                st.success(f"Crawled {len(visited)} pages")
            except Exception as e:
                st.error(f"Error: {e}")

    with tabs[9]:
        st.subheader("Email someone without showing your email ID (note)")
        st.info("In practice, the real sender is visible to mail servers. To mask your address to users, use a transactional service (e.g., SendGrid/Mailgun) with a custom domain or EmailJS client-side template. This demo app sends via Gmail SMTP (your address is visible).")

    with tabs[10]:
        st.subheader("Technical difference between Tuple and List")
        st.markdown("""
        - Tuple: immutable, fixed-size, usually faster, uses parentheses (1, 2, 3)
        - List: mutable, resizable, uses square brackets [1, 2, 3]
        - Use tuple for fixed collections (e.g., coordinates), list when you need to modify items
        """)
        st.code("""
coords = (10, 20)      # tuple
points = [1, 2, 3]     # list
# coords[0] = 5  # Error (immutable)
points.append(4)       # OK (mutable)
""", language="python")

    with tabs[11]:
        st.subheader("Create your own digital image using Python")
        w = st.slider("Width", 100, 1024, 512)
        h = st.slider("Height", 100, 1024, 512)
        text = st.text_input("Overlay Text", value="Pawan")
        if st.button("Generate Image"):
            img = Image.new('RGB', (w, h), color=(30, 60, 120))
            draw = ImageDraw.Draw(img)
            # simple gradient
            for y in range(h):
                c = int(255 * y / max(1, h-1))
                draw.line([(0, y), (w, y)], fill=(c//3, c//2, c))
            # center text
            try:
                from PIL import ImageFont
                font = ImageFont.load_default()
            except Exception:
                font = None
            tw, th = draw.textsize(text, font=font) if font else (len(text) * 6, 16)
            draw.text(((w - tw)//2, (h - th)//2), text, fill=(255, 255, 255), font=font)
            st.image(img, caption="Generated Image", use_column_width=True)
            out = io.BytesIO()
            img.save(out, format='PNG')
            st.download_button("Download PNG", data=out.getvalue(), file_name="custom_image.png", mime="image/png")

    with tabs[12]:
        st.subheader("Swap the faces in two images using Python (basic demo)")
        img1 = st.file_uploader("Upload Image 1", type=["png","jpg","jpeg"], key="fs1")
        img2 = st.file_uploader("Upload Image 2", type=["png","jpg","jpeg"], key="fs2")
        if st.button("Swap Faces") and img1 and img2:
            try:
                # load
                a = cv2.cvtColor(np.array(Image.open(img1).convert('RGB')), cv2.COLOR_RGB2BGR)
                b = cv2.cvtColor(np.array(Image.open(img2).convert('RGB')), cv2.COLOR_RGB2BGR)
                # detect faces
                cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
                fa = cascade.detectMultiScale(a, scaleFactor=1.1, minNeighbors=5)
                fb = cascade.detectMultiScale(b, scaleFactor=1.1, minNeighbors=5)
                if len(fa)==0 or len(fb)==0:
                    st.warning('Could not detect faces clearly in one or both images.')
                else:
                    (x1,y1,w1,h1) = fa[0]
                    (x2,y2,w2,h2) = fb[0]
                    face_a = a[y1:y1+h1, x1:x1+w1]
                    face_b = b[y2:y2+h2, x2:x2+w2]
                    # resize and swap regions (simple paste)
                    face_a_resized = cv2.resize(face_a, (w2, h2))
                    face_b_resized = cv2.resize(face_b, (w1, h1))
                    a_swapped = a.copy(); b_swapped = b.copy()
                    a_swapped[y1:y1+h1, x1:x1+w1] = face_b_resized
                    b_swapped[y2:y2+h2, x2:x2+w2] = face_a_resized
                    # show and offer download
                    st.image(cv2.cvtColor(a_swapped, cv2.COLOR_BGR2RGB), caption='Image 1 with face from Image 2', use_column_width=True)
                    st.image(cv2.cvtColor(b_swapped, cv2.COLOR_BGR2RGB), caption='Image 2 with face from Image 1', use_column_width=True)
                    out1 = io.BytesIO(); out2 = io.BytesIO()
                    Image.fromarray(cv2.cvtColor(a_swapped, cv2.COLOR_BGR2RGB)).save(out1, format='PNG')
                    Image.fromarray(cv2.cvtColor(b_swapped, cv2.COLOR_BGR2RGB)).save(out2, format='PNG')
                    st.download_button('Download Result 1', data=out1.getvalue(), file_name='face_swap_1.png', mime='image/png')
                    st.download_button('Download Result 2', data=out2.getvalue(), file_name='face_swap_2.png', mime='image/png')
            except Exception as e:
                st.error(f"Error: {e}")

def fullstack_projects():
    st.header("🧰 FullStack Projects")

    tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
        "Advanced Location Tracker",
        "NexusSearch",
        "Photo Email Sender",
        "Record & Send Video",
        "ChatGPT JS",
        "Voice ChatGPT",
        "Draggable Card"
    ])

    with tab1:
        html_loc = """
        <!DOCTYPE html>
        <html lang=\"en\">
        <head>
          <meta charset=\"UTF-8\">
          <title>Advanced Live Location Tracker</title>
          <style>
            * { margin: 0; padding: 0; box-sizing: border-box; }
            body { font-family: 'Segoe UI', sans-serif; background: linear-gradient(120deg, #1e3c72, #2a5298); height: 100vh; display: flex; justify-content: center; align-items: center; padding: 20px; }
            .glass-card { background: rgba(255, 255, 255, 0.1); backdrop-filter: blur(15px); border-radius: 20px; box-shadow: 0 8px 32px 0 rgba(0,0,0,0.25); padding: 30px; width: 100%; max-width: 600px; color: #fff; text-align: center; }
            h1 { margin-bottom: 20px; font-size: 2rem; }
            button { padding: 12px 30px; background-color: #ffffff; color: #2a5298; border: none; border-radius: 10px; font-size: 1rem; font-weight: bold; cursor: pointer; margin-top: 15px; }
            button:hover { background-color: #e6e6e6; }
            .info { margin-top: 20px; font-size: 1.1rem; line-height: 1.6; }
            #map { margin-top: 20px; width: 100%; height: 350px; border-radius: 15px; overflow: hidden; border: 2px solid #ffffff40; }
            #status { margin-top: 15px; font-weight: bold; font-size: 1rem; color: #ffd700; }
          </style>
        </head>
        <body>
          <div class=\"glass-card\">
            <h1>📍 Advanced Location Tracker</h1>
            <button onclick=\"getLocation()\">Get My Location</button>
            <div id=\"status\"></div>
            <div class=\"info\">
              <p><strong>Latitude:</strong> <span id=\"lat\">--</span></p>
              <p><strong>Longitude:</strong> <span id=\"lon\">--</span></p>
            </div>
            <div id=\"map\"></div>
          </div>
          <script>
            function getLocation() {
              const status = document.getElementById('status');
              const lat = document.getElementById('lat');
              const lon = document.getElementById('lon');
              const map = document.getElementById('map');
              status.textContent = '📡 Locating you...';
              if ('geolocation' in navigator) {
                navigator.geolocation.getCurrentPosition(function(position) {
                  const latitude = position.coords.latitude.toFixed(6);
                  const longitude = position.coords.longitude.toFixed(6);
                  lat.textContent = latitude;
                  lon.textContent = longitude;
                  status.textContent = '✅ Location found';
                  const mapUrl = `https://maps.google.com/maps?q=${latitude},${longitude}&z=15&output=embed`;
                  map.innerHTML = `<iframe width=\"100%\" height=\"100%\" src=\"${mapUrl}\" frameborder=\"0\" allowfullscreen></iframe>`;
                }, function(error) { status.textContent = '❌ Error: ' + error.message; });
              } else { status.textContent = '❌ Geolocation not supported'; }
            }
          </script>
        </body>
        </html>
        """
        st.components.v1.html(html_loc, height=700)

    with tab2:
        html_search = """
        <!DOCTYPE html>
        <html lang=\"en\">
        <head>
            <meta charset=\"UTF-8\">
            <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">
            <title>NexusSearch | Name Search Engine</title>
            <link href=\"https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap\" rel=\"stylesheet\">
            <style>
                :root { --primary:#6E48FF; --primary-dark:#5629E0; --dark:#1A1A2E; --light:#F8F9FF; --gray:#E2E4F0; --success:#00C897; }
                *{margin:0;padding:0;box-sizing:border-box}
                body{font-family:'Inter',sans-serif;background-color:var(--light);color:var(--dark);min-height:100vh;padding:2rem}
                .glass-card{background:rgba(255,255,255,.85);backdrop-filter:blur(12px);border-radius:16px;box-shadow:0 8px 32px rgba(31,38,135,.1);border:1px solid rgba(255,255,255,.18)}
                header{text-align:center;margin-bottom:3rem;padding-top:1rem}
                .logo{display:flex;align-items:center;justify-content:center;gap:.5rem;margin-bottom:.5rem}
                .logo-icon{width:32px;height:32px;background:linear-gradient(135deg,var(--primary),var(--primary-dark));border-radius:8px;display:grid;place-items:center;color:#fff;font-weight:700}
                h1{font-size:2.5rem;font-weight:700;background:linear-gradient(135deg,var(--primary),var(--primary-dark));-webkit-background-clip:text;background-clip:text;color:transparent;margin-bottom:.5rem}
                .subtitle{color:#64748B;font-size:1.1rem}
                .search-container{max-width:800px;margin:0 auto 3rem;padding:2rem}
                .search-box{display:flex;height:60px;margin-bottom:1.5rem}
                #searchInput{flex:1;padding:0 1.5rem;font-size:1.1rem;border:2px solid var(--gray);border-radius:12px 0 0 12px;outline:none}
                #searchButton{width:140px;background:linear-gradient(135deg,var(--primary),var(--primary-dark));color:#fff;border:none;border-radius:0 12px 12px 0;font-size:1.1rem;font-weight:600;cursor:pointer}
                .search-tips{display:flex;gap:1rem;flex-wrap:wrap;justify-content:center}
                .search-tip{background:var(--gray);padding:.5rem 1rem;border-radius:20px;font-size:.9rem;cursor:pointer}
                #results{max-width:800px;margin:0 auto}
                .result-item{padding:1.5rem;margin-bottom:1.5rem}
                .result-title{color:var(--dark);font-size:1.3rem;font-weight:600;margin-bottom:.5rem;text-decoration:none;display:block}
                .result-url{color:var(--success);font-size:.9rem;margin-bottom:.75rem;display:flex;align-items:center;gap:.5rem}
                .result-snippet{color:#64748B;line-height:1.6}
            </style>
        </head>
        <body>
            <header>
                <div class=\"logo\"><div class=\"logo-icon\">p</div><h1>Search</h1></div>
                <p class=\"subtitle\">Find web results for any name</p>
            </header>
            <main class=\"search-container glass-card\">
                <div class=\"search-box\">
                    <input type=\"text\" id=\"searchInput\" placeholder=\"Enter a name (e.g. 'John Doe')\" autofocus>
                    <button id=\"searchButton\"><span>Search</span></button>
                </div>
                <div class=\"search-tips\">
                    <div class=\"search-tip\" data-search=\"Elon Musk\">Elon Musk</div>
                    <div class=\"search-tip\" data-search=\"Taylor Swift\">Taylor Swift</div>
                    <div class=\"search-tip\" data-search=\"Satya Nadella\">Satya Nadella</div>
                    <div class=\"search-tip\" data-search=\"Serena Williams\">Serena Williams</div>
                </div>
            </main>
            <div id=\"results\"></div>
            <footer><p>made by pawan</p></footer>
            <script>
                const searchInput=document.getElementById('searchInput');
                const searchButton=document.getElementById('searchButton');
                const resultsDiv=document.getElementById('results');
                const searchTips=document.querySelectorAll('.search-tip');
                searchButton.addEventListener('click',searchName);
                searchInput.addEventListener('keypress',e=>e.key==='Enter'&&searchName());
                searchTips.forEach(t=>{t.addEventListener('click',()=>{searchInput.value=t.getAttribute('data-search');searchName();});});
                async function searchName(){
                    const name=searchInput.value.trim(); if(!name) return;
                    resultsDiv.innerHTML=`<div class=\"glass-card\" style=\"text-align:center;padding:3rem\"><div>Searching the web for \"${name}\"...</div></div>`;
                    const r=await mockSearchAPI(name); displayResults(r);
                }
                function displayResults(results){
                    if(!results||results.length===0){resultsDiv.innerHTML=`<div class=\"glass-card\" style=\"text-align:center;padding:2rem;color:#EF4444\">No results found for \"${searchInput.value}\"</div>`;return;}
                    let html=''; results.forEach(result=>{html+=`<div class=\"result-item glass-card\">\n<a href=\"${result.link}\" class=\"result-title\" target=\"_blank\">${result.title}</a>\n<div class=\"result-url\">${result.displayLink}</div>\n<p class=\"result-snippet\">${result.snippet}</p></div>`});
                    resultsDiv.innerHTML=html;
                }
                function mockSearchAPI(name){
                    return new Promise(resolve=>{setTimeout(()=>{resolve(generateMockResults(name));},800)});
                }
                function generateMockResults(name){
                    const domains=['linkedin.com','wikipedia.org','twitter.com','forbes.com','youtube.com'];
                    const professions=['entrepreneur','software engineer','actor','musician','scientist'];
                    const roles=['founder and CEO','lead developer','award-winning','world-renowned','pioneering'];
                    return Array.from({length:5},(_,i)=>{const d=domains[i%domains.length];return{title:`${name} - ${d.split('.')[0][0].toUpperCase()+d.split('.')[0].slice(1)}`,link:`https://www.${d}/${name.toLowerCase().replace(' ','-')}`,displayLink:d,snippet:`${name} is a ${roles[i%roles.length]} ${professions[i%professions.length]} known for ${['their groundbreaking work in technology','multiple award-winning performances','contributions to open source software','best-selling publications','innovative research'][i%5]}.`}});
                }
            </script>
        </body>
        </html>
        """
        st.components.v1.html(html_search, height=900, scrolling=True)

    with tab3:
        html_email = """
        <!DOCTYPE html>
        <html lang=\"en\">
        <head>
          <meta charset=\"UTF-8\"> <title>Photo Capture and Email Sender</title>
          <script src=\"https://cdn.jsdelivr.net/npm/emailjs-com@3/dist/email.min.js\"></script>
          <script>window.addEventListener('DOMContentLoaded',function(){emailjs.init('Z3CMgsavg_qAGSdKB');});</script>
          <style>
            body{font-family:Arial,sans-serif;text-align:center;margin-top:30px;background-color:#f5f5f5}
            video,canvas{border:2px solid #333;border-radius:8px;margin:10px auto;display:block}
            input,textarea{margin:10px auto;padding:10px;width:90%;max-width:400px;font-size:16px;border-radius:5px;border:1px solid #ccc;display:block}
            button{margin:10px;padding:12px 24px;font-size:16px;background-color:#007bff;color:#fff;border:none;border-radius:5px;cursor:pointer}
            button:hover{background-color:#0056b3}
          </style>
        </head>
        <body>
          <h2>📸 Capture Photo and Send via Email</h2>
          <video id=\"video\" width=\"320\" height=\"240\" autoplay></video>
          <button id=\"snap\">📷 Capture Photo</button>
          <canvas id=\"canvas\" width=\"320\" height=\"240\" style=\"display:none;\"></canvas>
          <input type=\"email\" id=\"to_email\" placeholder=\"Enter recipient email\" required>
          <textarea id=\"message\" rows=\"4\" placeholder=\"Enter your message like SMS...\" required></textarea>
          <button id=\"send\">📤 Send Photo via Email</button>
          <script>
            const video=document.getElementById('video'); const canvas=document.getElementById('canvas'); const ctx=canvas.getContext('2d'); let img='';
            navigator.mediaDevices.getUserMedia({video:true}).then(s=>{video.srcObject=s;}).catch(e=>alert('Webcam error: '+e));
            document.getElementById('snap').addEventListener('click',()=>{ctx.drawImage(video,0,0,canvas.width,canvas.height); img=canvas.toDataURL('image/png'); alert('✅ Photo Captured!');});
            document.getElementById('send').addEventListener('click',()=>{
              const to=document.getElementById('to_email').value.trim(); const msg=document.getElementById('message').value.trim();
              if(!to||!msg||!img){alert('❗ Please fill all fields and capture a photo.');return;}
              emailjs.send('service_mi21a8c','template_lxs7qn5',{to_email:to,message:msg,image_base64:img}).then(()=>{alert('✅ Email sent successfully!'); document.getElementById('to_email').value=''; document.getElementById('message').value='';}).catch(err=>{console.error(err); alert('❌ Failed to send email.');});
            });
          </script>
        </body>
        </html>
        """
        st.components.v1.html(html_email, height=900, scrolling=True)

    with tab4:
        html_video = """
        <!DOCTYPE html>
        <html lang=\"en\">
        <head>
          <meta charset=\"UTF-8\"> <title>Record & Send Video</title>
          <style>body{font-family:sans-serif;padding:20px} video{width:100%;max-width:500px} input,button{margin:10px 0;padding:10px;width:100%;max-width:500px}</style>
        </head>
        <body>
          <h2>🎥 Record & Send Video</h2>
          <video id=\"preview\" autoplay muted></video><br>
          <input id=\"emailOrPhone\" placeholder=\"Enter email or phone number\"><br>
          <button id=\"startBtn\">Start Recording</button>
          <button id=\"stopBtn\" disabled>Stop & Send</button>
          <p style=\"color:#666\">Backend expected at http://localhost:3000/send</p>
          <script>
            let mediaRecorder, recordedChunks=[]; const startBtn=document.getElementById('startBtn'); const stopBtn=document.getElementById('stopBtn'); const preview=document.getElementById('preview'); const input=document.getElementById('emailOrPhone');
            startBtn.onclick=async()=>{ const stream=await navigator.mediaDevices.getUserMedia({video:true,audio:true}); preview.srcObject=stream; recordedChunks=[]; mediaRecorder=new MediaRecorder(stream); mediaRecorder.ondataavailable=e=>e.data.size>0&&recordedChunks.push(e.data); mediaRecorder.onstop=async()=>{ const blob=new Blob(recordedChunks,{type:'video/webm'}); const fd=new FormData(); fd.append('video',blob,'video.webm'); fd.append('receiver',input.value); try{ const res=await fetch('http://localhost:3000/send',{method:'POST',body:fd}); const msg=await res.text(); alert(msg);}catch(e){alert('Failed to send: '+e);} preview.srcObject.getTracks().forEach(t=>t.stop()); }; mediaRecorder.start(); startBtn.disabled=true; stopBtn.disabled=false; };
            stopBtn.onclick=()=>{ mediaRecorder.stop(); startBtn.disabled=false; stopBtn.disabled=true; };
          </script>
        </body>
        </html>
        """
        st.components.v1.html(html_video, height=800, scrolling=True)

    with tab5:
        html_chatgpt_js = """
        <!DOCTYPE html>
        <html lang=\"en\"><head><meta charset=\"UTF-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\"><title>ChatGPT JavaScript Integration</title>
        <style> :root{--primary:#10a37f;--primary-dark:#0d8a6a;--bg:#f7f7f8;--card:#fff;--text:#343541} body{font-family:Segoe UI, Tahoma, Geneva, Verdana, sans-serif;background:var(--bg);margin:0;display:flex;justify-content:center;align-items:center;min-height:100vh} .chat-container{width:100%;max-width:800px;background:#fff;border-radius:12px;box-shadow:0 4px 20px rgba(0,0,0,.1);overflow:hidden;display:flex;flex-direction:column;height:80vh} .chat-header{background:var(--primary);color:#fff;padding:16px 24px;font-weight:bold;display:flex;align-items:center} .chat-header img{width:28px;margin-right:12px} .chat-messages{flex:1;padding:20px;overflow-y:auto;display:flex;flex-direction:column;gap:16px} .message{max-width:80%;padding:12px 16px;border-radius:18px;line-height:1.5} .user-message{align-self:flex-end;background:var(--primary);color:#fff;border-bottom-right-radius:4px} .bot-message{align-self:flex-start;background:#f0f0f0;color:#333;border-bottom-left-radius:4px} .chat-input-container{padding:16px;border-top:1px solid #e5e5e5;display:flex;gap:8px} .chat-input{flex:1;padding:12px 16px;border:1px solid #ddd;border-radius:24px;font-size:16px} .send-button{background:var(--primary);color:#fff;border:none;border-radius:24px;padding:0 24px;cursor:pointer} .typing-indicator{display:flex;padding:12px 16px;align-self:flex-start;background:#f0f0f0;border-radius:18px;border-bottom-left-radius:4px} .typing-dot{width:8px;height:8px;background:#6e6e80;border-radius:50%;margin:0 2px;animation:typingAnimation 1.4s infinite ease-in-out} @keyframes typingAnimation{0%,60%,100%{transform:translateY(0)}30%{transform:translateY(-5px)}}</style></head>
        <body><div class=\"chat-container\"><div class=\"chat-header\"><img src=\"https://upload.wikimedia.org/wikipedia/commons/0/04/ChatGPT_logo.svg\"/>ChatGPT API Demo</div>
        <div class=\"api-key-container\" style=\"padding:16px;background:#fff8e1;border-bottom:1px solid #ffe0b2;display:flex;gap:8px\"><input type=\"password\" class=\"api-key-input\" placeholder=\"Enter your OpenAI API key\" id=\"apiKeyInput\" style=\"flex:1;padding:8px 12px;border:1px solid #ddd;border-radius:4px\"><button class=\"save-key-button\" id=\"saveKeyButton\" style=\"background:#ffb74d;border:none;border-radius:4px;padding:8px 16px\">Save</button></div>
        <div class=\"chat-messages\" id=\"chatMessages\"><div class=\"message bot-message\">Hello! I'm ChatGPT. Ask me anything.</div></div>
        <div class=\"chat-input-container\"><input type=\"text\" class=\"chat-input\" placeholder=\"Type your message...\" id=\"userInput\"><button class=\"send-button\" id=\"sendButton\">Send</button></div></div>
        <script>document.addEventListener('DOMContentLoaded',function(){const chatMessages=document.getElementById('chatMessages');const userInput=document.getElementById('userInput');const sendButton=document.getElementById('sendButton');const apiKeyInput=document.getElementById('apiKeyInput');const saveKeyButton=document.getElementById('saveKeyButton');const savedApiKey=localStorage.getItem('chatgpt-api-key');if(savedApiKey){apiKeyInput.value=savedApiKey}saveKeyButton.addEventListener('click',function(){const apiKey=apiKeyInput.value.trim();if(apiKey){localStorage.setItem('chatgpt-api-key',apiKey);addMessage('API key saved successfully!','bot');apiKeyInput.type='password'}});apiKeyInput.addEventListener('dblclick',function(){this.type=this.type==='password'?'text':'password'});sendButton.addEventListener('click',sendMessage);userInput.addEventListener('keypress',function(e){if(e.key==='Enter'){sendMessage()}});function sendMessage(){const message=userInput.value.trim();if(!message) return;addMessage(message,'user');userInput.value='';const typing=document.createElement('div');typing.className='typing-indicator';typing.innerHTML='<div class="typing-dot"></div><div class="typing-dot"></div><div class="typing-dot"></div>';chatMessages.appendChild(typing);chatMessages.scrollTop=chatMessages.scrollHeight;const apiKey=localStorage.getItem('chatgpt-api-key');if(!apiKey){typing.remove();addMessage('Please enter and save your OpenAI API key first.','bot');return}fetch('https://api.openai.com/v1/chat/completions',{method:'POST',headers:{'Content-Type':'application/json','Authorization':`Bearer ${apiKey}`},body:JSON.stringify({model:'gpt-3.5-turbo',messages:[{role:'system',content:'You are a helpful assistant.'},{role:'user',content:message}],temperature:0.7})}).then(r=>{if(!r.ok){return r.json().then(err=>{throw new Error(err.error?.message||'Failed')})}return r.json()}).then(d=>{typing.remove();addMessage(d.choices[0].message.content,'bot')}).catch(e=>{typing.remove();addMessage('Error: '+e.message,'bot')})}function addMessage(text,sender){const el=document.createElement('div');el.className=`message ${sender}-message`;el.textContent=text;const t=document.querySelector('.typing-indicator');if(t){t.remove()}chatMessages.appendChild(el);chatMessages.scrollTop=chatMessages.scrollHeight}});
        </script></body></html>
        """
        st.components.v1.html(html_chatgpt_js, height=800, scrolling=True)

    with tab6:
        html_voice = """
        <!DOCTYPE html><html lang=\"en\"><head><meta charset=\"UTF-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\"><title>Voice-Controlled ChatGPT</title>
        <style>body{font-family:'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;max-width:800px;margin:0 auto;padding:20px;background:#f5f5f5}.container{background:#fff;border-radius:10px;padding:20px;box-shadow:0 2px 10px rgba(0,0,0,.1)}#chatbox{height:400px;border:1px solid #ddd;border-radius:5px;padding:15px;margin-bottom:20px;overflow-y:auto;background:#fafafa}.user-message{background:#e3f2fd;padding:8px 12px;border-radius:18px;margin-bottom:10px;max-width:80%;margin-left:auto}.bot-message{background:#f1f1f1;padding:8px 12px;border-radius:18px;margin-bottom:10px;max-width:80%}#startBtn{background:#4CAF50;color:#fff;padding:10px 15px;border:none;border-radius:5px;cursor:pointer;font-weight:bold}</style></head>
        <body><div class=\"container\"><h1>Voice-Controlled ChatGPT</h1><input type=\"password\" id=\"apiKey\" placeholder=\"Enter your OpenAI API key\"><div id=\"chatbox\"></div><div><button id=\"startBtn\">🎤 Start Listening</button></div><div id=\"status\">Press the button and speak to ask a question</div></div>
        <script>const chatbox=document.getElementById('chatbox');const startBtn=document.getElementById('startBtn');const statusEl=document.getElementById('status');const apiKeyInput=document.getElementById('apiKey');const SR=window.SpeechRecognition||window.webkitSpeechRecognition;let recognition,isListening=false;if(SR){recognition=new SR();recognition.continuous=false;recognition.interimResults=false;recognition.lang='en-US';recognition.onstart=()=>{isListening=true;statusEl.textContent='Listening...'};recognition.onend=()=>{isListening=false;statusEl.textContent='Press the button to speak again'};recognition.onerror=(e)=>{statusEl.textContent='Error: '+e.error};recognition.onresult=async (e)=>{const transcript=e.results[0][0].transcript;addMessage(transcript,'user');statusEl.textContent='Processing...';try{const r=await fetch('https://api.openai.com/v1/chat/completions',{method:'POST',headers:{'Content-Type':'application/json','Authorization':`Bearer ${apiKeyInput.value.trim()}`},body:JSON.stringify({model:'gpt-3.5-turbo',messages:[{role:'system',content:'You are a helpful assistant. Respond concisely.'},{role:'user',content:transcript}],temperature:0.7,max_tokens:300})});if(!r.ok){const ejson=await r.json();throw new Error(ejson.error?.message||'Failed')}const data=await r.json();addMessage(data.choices[0].message.content,'bot');statusEl.textContent='Response received';}catch(err){addMessage('Error: '+err.message,'bot');statusEl.textContent='Error occurred'}}}else{startBtn.disabled=true;statusEl.textContent='Speech recognition not supported in your browser'}startBtn.addEventListener('click',()=>{if(!isListening){if(!apiKeyInput.value.trim()){statusEl.textContent='Please enter your OpenAI API key first';return}try{recognition.start()}catch{}}else{recognition.stop()}});function addMessage(text,sender){const div=document.createElement('div');div.className=sender==='user'?'user-message':'bot-message';div.textContent=text;chatbox.appendChild(div);chatbox.scrollTop=chatbox.scrollHeight}
        </script></body></html>
        """
        st.components.v1.html(html_voice, height=800, scrolling=True)

    with tab7:
        html_drag = """
        <!DOCTYPE html><html lang=\"en\"><head><meta charset=\"UTF-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\"><title>Draggable Card</title>
        <style>body{font-family:'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;background:linear-gradient(135deg,#f5f7fa 0%,#c3cfe2 100%);height:100vh;margin:0;display:flex;justify-content:center;align-items:center;overflow:hidden}.draggable-container{position:absolute;width:250px;border-radius:15px;overflow:hidden;box-shadow:0 20px 40px rgba(0,0,0,.2);cursor:grab;transition:all .3s ease;z-index:10}.draggable-container:active{cursor:grabbing;box-shadow:0 25px 50px rgba(0,0,0,.3);transform:scale(1.01)}.draggable-header{background:linear-gradient(90deg,#ff7e5f 0%,#feb47b 100%);color:#fff;padding:15px;font-size:18px;font-weight:bold;text-align:center;user-select:none}.draggable-image{width:100%;height:200px;object-fit:cover;display:block}.draggable-footer{background:#f8f9fa;padding:12px;text-align:center;font-size:14px;color:#666;border-top:1px solid #eee}.drop-indicator{position:fixed;top:0;left:0;width:100%;height:100%;pointer-events:none;display:flex;justify-content:center;align-items:center;font-size:24px;color:rgba(0,0,0,0.1);font-weight:bold;z-index:1}</style></head>
        <body><div class=\"drop-indicator\">Drop anywhere on screen</div><div class=\"draggable-container\" id=\"draggableDiv\"><div class=\"draggable-header\">linux world</div><div class=\"draggable-content\"><img src=\"https://picsum.photos/seed/lw/400/200\" class=\"draggable-image\"></div><div class=\"draggable-footer\">Drag me</div></div>
        <script>const d=document.getElementById('draggableDiv');let drag=false,ox,oy;d.addEventListener('mousedown',e=>{drag=true;ox=e.clientX-d.getBoundingClientRect().left;oy=e.clientY-d.getBoundingClientRect().top;d.style.transition='none';document.body.style.cursor='grabbing';e.preventDefault()});document.addEventListener('mousemove',e=>{if(!drag)return;const x=e.clientX-ox;const y=e.clientY-oy;const maxX=window.innerWidth-d.offsetWidth;const maxY=window.innerHeight-d.offsetHeight;d.style.left=`${Math.max(0,Math.min(x,maxX))}px`;d.style.top=`${Math.max(0,Math.min(y,maxY))}px`});document.addEventListener('mouseup',()=>{if(drag){drag=false;d.style.transition='all .3s ease';document.body.style.cursor='';d.style.transform='scale(1)';setTimeout(()=>{d.style.transform='scale(1.02)';setTimeout(()=>{d.style.transform='scale(1)';},100)},10)}});function center(){d.style.left=`${(window.innerWidth-d.offsetWidth)/2}px`;d.style.top=`${(window.innerHeight-d.offsetHeight)/2}px`}window.addEventListener('load',center);window.addEventListener('resize',center);
        </script></body></html>
        """
        st.components.v1.html(html_drag, height=600)

def ai_llm_section():
    st.header("🤖 AI & LLM Tools")

    # Configure Gemini key from secrets when available
    gemini_key = st.secrets.get("google", {}).get("api_key", "")
    if gemini_key:
        try:
            genai.configure(api_key=gemini_key)
        except Exception:
            pass

    tabs = st.tabs(["Website Q&A (Gemini)", "Streaming Chat (Gemini)", "Gemini Chat Starter"])    

    with tabs[0]:
        st.subheader("Website-based Q&A (scrapes content and answers)")
        url = st.text_input("Website URL", value="https://pawanvgu.netlify.app/")
        q = st.text_input("Ask a question about this website", value="tell me how many total all skills")
        if st.button("Ask (Gemini-OpenAI compatible)"):
            try:
                resp = requests.get(url, timeout=10)
                soup = BeautifulSoup(resp.text, features="html.parser")
                site_text = soup.get_text(separator=" ", strip=True)

                # Use Gemini's OpenAI-compatible endpoint via google.generativeai SDK not available; use REST-compatible with requests
                # Fallback to standard google-generativeai SDK
                if not gemini_key:
                    st.error("Gemini API key missing in secrets.")
                else:
                    model = genai.GenerativeModel("gemini-1.5-flash")
                    prompt = f"You are AI Assistant. Greet with a welcome message. Use the following site content to answer: {site_text}\n\nUser: {q}"
                    out = model.generate_content(prompt)
                    st.success(out.text)
            except Exception as e:
                st.error(f"Error: {e}")

    with tabs[1]:
        st.subheader("Streaming Chat (Gemini)")
        user_prompt = st.text_input("Prompt", value="Give me a full form of HTML.")
        if st.button("Stream Response"):
            if not gemini_key:
                st.error("Gemini API key missing in secrets.")
            else:
                try:
                    model = genai.GenerativeModel("gemini-1.5-flash")
                    stream = model.generate_content(user_prompt, stream=True)
                    placeholder = st.empty()
                    acc = ""
                    for chunk in stream:
                        acc += getattr(chunk, 'text', '') or ''
                        placeholder.markdown(acc)
                except Exception as e:
                    st.error(f"Error: {e}")

    with tabs[2]:
        st.subheader("Gemini Chat Starter")
        if not gemini_key:
            st.info("Add your Gemini key in `.streamlit/secrets.toml` under [google].")
        else:
            try:
                model = genai.GenerativeModel("gemini-1.5-flash")
                chat = model.start_chat(history=[{"role":"user","parts":["You are acting like a full stack developer. Help students by generating code, solving errors, debugging, and providing guidance."]}])
                ask = st.text_input("Ask Gemini", value="What is HTML?")
                if st.button("Send to Gemini"):
                    resp = chat.send_message(ask)
                    st.write(resp.text)
            except Exception as e:
                st.error(f"Error: {e}")

# ==================== Main App ====================
def main():
    st.sidebar.title("Navigation")
    app_mode = st.sidebar.radio("Select Section", [
        "Dashboard",
        "Linux & Docker",
        "AWS EC2 Management",
        "Communication Tools",
        "Media Tools",
        "Python Tasks",
        "FullStack Projects",
        "AI & LLM"
    ])
    
    st.title("⚙️ Command Center")
    
    if app_mode == "Dashboard":
        # Header Section with Branding
        st.markdown("""
        <div style="background: linear-gradient(90deg, #1e3c72 0%, #2a5298 100%); padding: 2rem; border-radius: 10px; margin-bottom: 2rem;">
            <h1 style="color: white; text-align: center; margin: 0;">🛠️ Menu Bash Project</h1>
            <h3 style="color: #e0e6ed; text-align: center; margin: 0.5rem 0;">Linux Remote Management System</h3>
            <p style="color: #b8c6db; text-align: center; margin: 0;">Developed by: <strong>Pawan Kumar</strong></p>
            <p style="color: #b8c6db; text-align: center; margin: 0; font-size: 0.9rem;">Linux World Pvt. Ltd.</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Personal Card
        st.subheader("👤 Personal")
        st.markdown("""
        <div style="background: #ffffff; padding: 1rem 1.25rem; border-radius: 8px; border: 1px solid #e5e7eb;">
            <div style="font-size: 1.1rem; font-weight: 600;">PAWAN KUMAR</div>
            <div style="color:#374151; margin-top: .25rem;">Computer Science Engineer</div>
            <div style="margin-top:.5rem; color:#111827;">📞 8227031017</div>
            <div>✉️ <a href="mailto:pawan841509@gmail.com">pawan841509@gmail.com</a></div>
            <div>🔗 <a href="https://www.linkedin.com/in/pawan-kumar-60a409251" target="_blank">LinkedIn</a> · <a href="https://github.com/pawan2570" target="_blank">GitHub</a></div>
        </div>
        """, unsafe_allow_html=True)

        # Project Overview
        st.subheader("📋 Project Overview")
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.markdown("""
            **Task Description:**
            - Remote Linux server management via SSH
            - 28+ pre-configured Linux commands
            - Docker container management
            - System monitoring and automation
            - Real-time command execution with output display
            
            **Key Features:**
            - 🔐 Secure SSH authentication
            - 🐧 Complete Linux command suite
            - 📊 System performance monitoring
            - 🐳 Docker management tools
            - 💻 Custom command execution
            """)
        
        with col2:
            st.markdown("""
            **Technology Stack:**
            - Python + Streamlit
            - Paramiko (SSH)
            - Real-time monitoring
            - Responsive UI
            
            **Target Environment:**
            - Linux servers
            - Docker containers
            - Remote administration
            """)
        
        # System Metrics
        st.subheader("📊 Local System Overview")
        col1, col2, col3, col4 = st.columns(4)
        
        col1.metric("CPU Usage", f"{psutil.cpu_percent()}%")
        col2.metric("Memory Usage", f"{psutil.virtual_memory().percent}%")
        
        # Get disk usage for Windows (C: drive) or Linux (/)
        try:
            if os.name == 'nt':  # Windows
                disk_path = 'C:\\'
            else:  # Linux/Unix
                disk_path = '/'
            disk_usage = psutil.disk_usage(disk_path)
            col3.metric("Disk Usage", f"{disk_usage.percent}%")
        except Exception as e:
            col3.metric("Disk Usage", "N/A")
            
        col4.metric("Active Sessions", "1")
        
        # Quick Actions
        st.subheader("🚀 Quick Actions")
        action_col1, action_col2, action_col3 = st.columns(3)
        
        with action_col1:
            if st.button("🐧 Linux & Docker", use_container_width=True):
                st.info("👈 Use sidebar to navigate to 'Linux & Docker'")
        
        with action_col2:
            if st.button("☁️ AWS EC2", use_container_width=True):
                st.info("👈 Use sidebar to navigate to 'AWS EC2 Management'")
        
        with action_col3:
            if st.button("📞 Communication", use_container_width=True):
                st.info("👈 Use sidebar to navigate to 'Communication Tools'")
        
        # Project Statistics
        st.subheader("📈 Project Statistics")
        stats_col1, stats_col2, stats_col3, stats_col4 = st.columns(4)
        
        stats_col1.metric("Total Commands", "28", "Linux")
        stats_col2.metric("Modules", "7", "Active")
        stats_col3.metric("Security", "SSH", "Encrypted")
        stats_col4.metric("Platform", "Multi", "OS Support")
        
        # About Section
        st.subheader("🏢 About")
        st.markdown("""
        <div style="background: #f8f9fa; padding: 1.5rem; border-radius: 8px; border-left: 4px solid #1e3c72;">
            <p><strong>Menu Bash Project</strong> is a comprehensive Linux remote management solution designed for system administrators and DevOps engineers.</p>
            <p>This project was developed as part of the automation initiative at <strong>Linux World Pvt. Ltd.</strong> to streamline remote server management tasks.</p>
            <p><em>Empowering administrators with efficient remote Linux management capabilities.</em></p>
        </div>
        """, unsafe_allow_html=True)
    
    elif app_mode == "Linux & Docker":
        linux_automation()
    
    elif app_mode == "AWS EC2 Management":
        aws_ec2_management()
    
    elif app_mode == "Communication Tools":
        communication_tools()
    
    elif app_mode == "Media Tools":
        media_tools()
    
    elif app_mode == "Python Tasks":
        python_tasks()
    
    elif app_mode == "FullStack Projects":
        fullstack_projects()
    
    elif app_mode == "AI & LLM":
        ai_llm_section()

# Handle position updates from JavaScript
def handle_position_update(position):
    st.session_state.position = position

# Run the app
if __name__ == "__main__":
    main()