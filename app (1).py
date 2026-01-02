import streamlit as st
import cv2
import numpy as np
import tempfile
import os

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="NightVision AI", layout="wide", page_icon="👁️")

# --- CSS FOR STYLING ---
st.markdown("""
    <style>
    .main {
        background-color: #0e1117;
        color: #ffffff;
    }
    .stButton>button {
        background-color: #00ADB5;
        color: white;
    }
    </style>
    """, unsafe_allow_html=True)

# --- HEADER SECTION ---
st.title("👁️ NightVision AI: CCTV Enhancement Console")
st.markdown("""
> **Mission:** Restore visibility in low-light, high-noise surveillance footage for forensic analysis.
""")

st.divider()

# --- PROCESSING FUNCTIONS ---

def enhance_frame(frame):
    """
    Applies a pipeline of Computer Vision techniques to enhance the image.
    1. Denoising
    2. CLAHE (Adaptive Histogram Equalization)
    3. Gamma Correction
    4. Sharpening
    """
    
    # 1. Convert to LAB color space to separate lightness from color
    lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)

    # 2. Apply CLAHE to the L-channel (Lightness)
    # This brings out details in dark areas without blowing out bright lights
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    cl = clahe.apply(l)

    # 3. Merge channels back
    limg = cv2.merge((cl, a, b))
    enhanced = cv2.cvtColor(limg, cv2.COLOR_LAB2BGR)

    # 4. Slight Denoising (Fast NlMeans is too slow for real-time, using Gaussian for prototype speed)
    enhanced = cv2.GaussianBlur(enhanced, (3, 3), 0)

    # 5. Sharpening Kernel to fix blur
    kernel = np.array([[0, -1, 0],
                       [-1, 5,-1],
                       [0, -1, 0]])
    enhanced = cv2.filter2D(enhanced, -1, kernel)
    
    # 6. Brightness/Gamma Correction
    gamma = 1.2
    invGamma = 1.0 / gamma
    table = np.array([((i / 255.0) ** invGamma) * 255 for i in np.arange(0, 256)]).astype("uint8")
    enhanced = cv2.LUT(enhanced, table)

    return enhanced

# --- MAIN APP LOGIC ---

col1, col2 = st.columns([1, 2])

with col1:
    st.subheader("1. Upload Evidence")
    uploaded_file = st.file_uploader("Choose a CCTV Video file", type=['mp4', 'avi', 'mov'])
    
    st.info("💡 **Prototype Tip:** Upload short clips (5-10 seconds) for faster processing.")

if uploaded_file is not None:
    # Save uploaded file to a temporary file
    tfile = tempfile.NamedTemporaryFile(delete=False)
    tfile.write(uploaded_file.read())
    video_path = tfile.name

    cap = cv2.VideoCapture(video_path)
    
    # Get video properties
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = int(cap.get(cv2.CAP_PROP_FPS))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    with col2:
        st.subheader("2. Enhancement Preview")
        
        # Prepare Output Video
        output_path = os.path.join(tempfile.gettempdir(), "enhanced_output.mp4")
        # Using mp4v codec for broad compatibility
        fourcc = cv2.VideoWriter_fourcc(*'mp4v') 
        out = cv2.VideoWriter(output_path, fourcc, fps, (width * 2, height))

        # UI Elements for progress
        progress_bar = st.progress(0)
        status_text = st.empty()
        image_spot = st.empty()

        if st.button("Start Enhancement Protocol"):
            frame_count = 0
            
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break

                # Process Frame
                enhanced_frame = enhance_frame(frame)

                # Create Side-by-Side Comparison
                comparison = np.hstack((frame, enhanced_frame))
                
                # Write to output video
                out.write(comparison)

                # Update UI (Show every 5th frame to save resources)
                if frame_count % 5 == 0:
                    # Convert BGR to RGB for Streamlit display
                    display_frame = cv2.cvtColor(comparison, cv2.COLOR_BGR2RGB)
                    image_spot.image(display_frame, caption=f"Processing Frame {frame_count}/{total_frames}", use_container_width=True)
                
                # Update Progress
                frame_count += 1
                progress_bar.progress(min(frame_count / total_frames, 1.0))

            cap.release()
            out.release()
            status_text.success("Processing Complete!")
            
            # Download Button
            with open(output_path, "rb") as file:
                btn = st.download_button(
                    label="⬇️ Download Enhanced Evidence",
                    data=file,
                    file_name="enhanced_cctv.mp4",
                    mime="video/mp4"
                )