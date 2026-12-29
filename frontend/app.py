import os, time
import httpx
import streamlit as st

API = os.getenv("API_URL", "http://backend:8000")
TOKEN_URL = os.getenv("TOKEN_URL", "http://keycloak:8080/realms/rag/protocol/openid-connect/token")
st.set_page_config(page_title="Secure knowledge search", layout="centered")

def api(method, path, **kw):
    try:
        r = httpx.request(method, API + path, timeout=90,
                          headers={"Authorization": f"Bearer {st.session_state.token}"}, **kw)
    except httpx.HTTPError:
        st.error("The API is not reachable. Check the backend container."); st.stop()
    if r.status_code == 401:
        st.session_state.clear(); st.rerun()
    if r.is_error:
        st.error(f"Request failed ({r.status_code}): {r.text[:200]}"); st.stop()
    return r.json()

if "token" not in st.session_state:
    st.title("Sign in")
    with st.form("login"):
        u, p = st.text_input("Username"), st.text_input("Password", type="password")
        if st.form_submit_button("Sign in"):
            r = httpx.post(TOKEN_URL, data={"grant_type": "password", "client_id": "rag-ui", "username": u, "password": p})
            if r.is_success:
                st.session_state.token = r.json()["access_token"]; st.rerun()
            st.error("Wrong username or password.")
    st.stop()

me = api("GET", "/me")
with st.sidebar:
    st.write(f"**{me['username']}**")
    st.write(f"Tenant: {me['tenant']}\n\nDepartment: {me['department']}\n\nClearance: {me['clearance']}")
    if st.button("Sign out"):
        st.session_state.clear(); st.rerun()

# Tabs are only a convenience. The API enforces every permission.
names = ["Ask"] + (["Upload"] if {"editor", "admin"} & set(me["roles"]) else []) + (["Admin"] if "admin" in me["roles"] else [])
tabs = dict(zip(names, st.tabs(names)))

with tabs["Ask"]:
    with st.form("ask"):
        q = st.text_area("Your question")
        go = st.form_submit_button("Ask")
    if go and q.strip():
        res = api("POST", "/query", json={"question": q})
        st.write(res["answer"])
        if res["sources"]:
            st.caption("Sources: " + ", ".join(res["sources"]))

if "Upload" in tabs:
    with tabs["Upload"]:
        f = st.file_uploader("Document", type=["txt", "md", "pdf"])
        dept = st.selectbox("Department", ["general", "engineering", "hr"])
        cls = st.selectbox("Classification", ["public", "internal", "confidential"])
        if st.button("Upload document", disabled=f is None):
            res = api("POST", "/documents", files={"file": (f.name, f.getvalue())},
                      data={"department": dept, "classification": cls})
            st.success(f"Uploaded {f.name} ({res['chunks']} chunks).")

if "Admin" in tabs:
    with tabs["Admin"]:
        name = st.text_input("Username to change")
        a, b = st.columns(2)
        for col, label, val in ((a, "Revoke access", True), (b, "Restore access", False)):
            if col.button(label) and name:
                api("POST", "/revocations", json={"username": name, "revoked": val}); st.success("Saved.")
        rows = api("GET", "/audit")
        for row in rows:
            row["ts"] = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(row["ts"]))
        st.dataframe(rows)
