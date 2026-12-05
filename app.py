"""ClipForge Studio web app. Run with:  streamlit run app.py"""
import streamlit as st

from src import planner
from src.pipeline import LANG_NAMES, make_storyboard, render_video
from src.schemas import SceneSpec, StoryboardPlan

st.set_page_config(page_title="ClipForge Studio", page_icon="🎬")
st.title("🎬 ClipForge Studio")
st.caption("Type a prompt. Get a narrated AI video. 100% free.")

with st.sidebar:
    st.header("Settings")
    lang = st.selectbox("Language", list(LANG_NAMES), format_func=LANG_NAMES.get)
    gender = st.radio("Voice", ["Female", "Male"], horizontal=True)
    scenes = st.slider("Scenes", 3, 8, 5)
    hd = st.radio("Quality", ["HD 1080p (best)", "Fast 720p"]).startswith("HD")
    engine = "google" if st.radio("Voice engine", ["Auto (best voices)", "Google (most reliable)"]).startswith("Google") else "auto"

if lang == "ur":  # right-to-left text boxes for Urdu
    st.markdown("<style>textarea{direction:rtl;text-align:right}</style>", unsafe_allow_html=True)

prompt = st.text_area("What should the video be about?", placeholder="e.g. The history of tea")

if st.button("1. Create script", type="primary", disabled=not prompt.strip()):
    with st.spinner("Writing your script..."):
        try:
            st.session_state.plan = make_storyboard(prompt.strip(), lang, scenes)
            st.session_state.fallback = planner.last_used_fallback
            st.session_state.plan_lang = lang
            st.session_state.ver = st.session_state.get("ver", 0) + 1
            st.session_state.pop("video", None)
        except Exception as exc:
            st.error(str(exc))

plan: StoryboardPlan | None = st.session_state.get("plan")
if plan:
    ver = st.session_state.ver
    st.subheader("Your script (you can edit it)")
    if st.session_state.get("fallback"):
        st.warning("The free script AI did not answer, so this is a simple template. "
                   "Edit the text below yourself, or click '1. Create script' again to retry.")
    title = st.text_input("Title", plan.title, key=f"t{ver}")
    edited = []
    for s in plan.scenes:
        with st.expander(f"Scene {s.id}", expanded=True):
            narr = st.text_area("Narration (spoken)", s.narration, key=f"n{ver}-{s.id}")
            vis = st.text_area("Picture description (English)", s.visual_prompt, key=f"v{ver}-{s.id}")
        edited.append(SceneSpec(id=s.id, duration_sec=s.duration_sec,
                                narration=narr or s.narration, visual_prompt=vis or s.visual_prompt))

    stale = st.session_state.get("plan_lang") != lang
    if stale:
        st.warning(f"This script is in {LANG_NAMES[st.session_state.plan_lang]}. "
                   f"Click '1. Create script' again to make it in {LANG_NAMES[lang]}.")
    if st.button("2. Make video", type="primary", disabled=stale):
        final_plan = StoryboardPlan(title=title or plan.title, scenes=edited)
        bar = st.progress(0.0)
        with st.status("Making your video (about 20-30 seconds per scene)...", expanded=True) as status:
            try:
                report = render_video(final_plan, lang, gender, hd=hd, log=st.write, progress=bar.progress, engine=engine)
                st.session_state.video = report
                status.update(label="Done!", state="complete")
            except Exception as exc:
                status.update(label=f"Failed: {exc}", state="error")

report = st.session_state.get("video")
if report:
    st.video(report.output_path)
    with open(report.output_path, "rb") as f:
        st.download_button("⬇ Download video", f, file_name="clipforge-video.mp4", mime="video/mp4")
    st.caption(f"Length: {report.total_duration_sec}s | Cost: ${report.estimated_cost_usd}")
