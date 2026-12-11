# Production Deployment Guide

This guide provides step-by-step instructions for deploying the **AI-Powered Research Paper Assistant** to cloud environments (Vercel, Render, PostgreSQL, and Docker).

---

## 1. Local Containerized Deployment (Docker Compose)

The repository includes a ready-to-run `docker-compose.yml` file configuring PostgreSQL, FastAPI Backend, and Nginx Frontend.

### Steps:
1. Clone the repository and navigate to root:
   ```bash
   git clone <repo-url>
   cd ai-research-assistant
   ```
2. Create root `.env` file (copy from `.env.example`):
   ```bash
   cp .env.example .env
   ```
3. Set your `OPENAI_API_KEY` in `.env`.
4. Launch containers:
   ```bash
   docker-compose up --build
   ```
5. Access the application:
   - Frontend: `http://localhost`
   - Backend API Docs: `http://localhost:8000/docs`

---

## 2. Frontend Deployment on Vercel

1. Push code to GitHub.
2. Sign in to [Vercel](https://vercel.com) and click **Add New Project**.
3. Select your GitHub repository.
4. Set **Root Directory** to `frontend`.
5. Set **Build Command**: `npm run build`
6. Set **Output Directory**: `dist`
7. Add Environment Variable:
   - `VITE_API_BASE_URL`: `https://your-backend-render-url.onrender.com/api/v1`
8. Click **Deploy**. Vercel will process `vercel.json` and deploy your SPA.

---

## 3. Backend Deployment on Render

1. Sign in to [Render](https://render.com).
2. Click **New +** -> **Blueprints**.
3. Connect your GitHub repository. Render will automatically detect `backend/render.yaml`.
4. Render will provision:
   - Managed **PostgreSQL Database** (`ai-research-assistant-db`).
   - Python 3.12 Web Service (`ai-research-assistant-backend`).
5. Configure Environment Variables in Render Dashboard:
   - `OPENAI_API_KEY`: `sk-proj-your-api-key`
   - `OPENAI_MODEL`: `gpt-4o-mini`
6. Click **Deploy**.

---

## 4. Production Security Checklists

- [x] Set strong `SECRET_KEY` in backend environment settings.
- [x] Enforce HTTPS / TLS on Vercel and Render endpoints.
- [x] Verify `X-Frame-Options` and `SecurityHeadersMiddleware` headers.
- [x] Configure CORS allowed origins to match frontend Vercel domain.
