<h1 align="center">Hi, I'm Blindworks </h1>
<p align="center">
Full-Stack Developer (Java / Spring Boot · Angular) — focused on clean architecture, developer experience, and pragmatic solutions.
</p>
<p align="center">
  <a href="https://github.com/Blindworks">GitHub</a> ·
  <a href="https://www.linkedin.com/in/benedikt-lind-5970242a1/">LinkedIn</a> ·
  <a href="https://blindworks.github.io">Website</a>
</p>

---

<!--ACTIVITY:START-->
### ⚡ What's happening right now (last 30 days)

| Commits | Pull Requests | Reviews | Issues | Active repos |
|:---:|:---:|:---:|:---:|:---:|
| **93** | **100** | **0** | **0** | **4** |

| Repository | Language | Commits 7d | Commits 30d | Open PRs | Merged PRs 30d | Last push |
|:---|:---|---:|---:|---:|---:|:---|
| [household-manager](https://github.com/Blindworks/household-manager) | Java | 64 🔥🔥🔥 | 65 | 2 | 50 | just now |
| 🔒 [praxis_manager](https://github.com/Blindworks/praxis_manager) | Java | 20 🔥🔥 | 20 | 1 | 20 | 2 days ago |
| [Blindworks](https://github.com/Blindworks/Blindworks) | Python | 2 | 2 | 0 | 1 | just now |
| 🔒 [unbescheiden](https://github.com/Blindworks/unbescheiden) | Java | 0 | 6 | 3 | 6 | 9 days ago |

<sub>Commits counted on default branches. Auto-updated 2026-12-01 17:51 CET.</sub>
<!--ACTIVITY:END-->

<details>
<summary><b>📊 GitHub metrics</b></summary>
<p align="center">
  <img src="metrics.overview.svg" alt="GitHub metrics" />
</p>
<p align="center">
  <img src="metrics.activity.svg" alt="Recent activity" />
</p>
</details>

---

## Current Projects

---

### **PACR — Adaptive Running Intelligence**
Performance-adaptive running system that dynamically adjusts training based on real effort, recovery state and historical performance.  
_Angular 20 (Standalone) · Spring Boot 3.3 · PostgreSQL · Garmin/Strava Integration · AI-Driven Training Logic_

- Adaptive pacing engine based on performance deviation
- Automatic workload correction (volume & intensity)
- Fatigue-aware progression model
- VO₂max trend interpretation & stamina modeling
- Garmin / Strava data ingestion pipeline
- Planned Whoop-style recovery integration
- Structured training blocks (Base / Build / Peak logic)
- Clean domain separation with scalable SaaS-ready architecture

> Not another static training plan — but a feedback-driven performance system.

---

### **Household Manager**
Household utility tracking with meter readings, weekly consumption insights, and cost overview.  
_Spring Boot · Angular (Standalone) · MariaDB/MySQL_

- Dashboard with latest readings, weekly consumption, and cost estimates
- Trend indicators vs. previous week
- Meter types: electricity, gas, and water
- CSV import for historical readings
- Consumption analytics and basic pricing support

---

### **Treadmill Scanner**
ESP32-based IoT system for live extraction and monitoring of treadmill data via Bluetooth Low Energy.  
_ESP32 DevKit · PlatformIO · NimBLE · Node.js · SQLite · FTMS Protocol_

- Real-time BLE connection to Reebok Z-Tech treadmill
- FTMS (Fitness Machine Service) protocol implementation
- Modular architecture with 8 specialized components
- Embedded web interface for live monitoring and control
- Node.js backend with SQLite for centralized data storage
- HTML dashboard with live charts and metrics
- Direct MAC address connection (2–5s connection time)
- Thread-safe status management and watchdog timer optimization

---

### **ChatQ Assist**
AI-powered FAQ/Support chatbot with RAG pipeline for SMBs.  
_Spring Boot 3.2 · LangChain4j · OpenAI GPT-4 · PostgreSQL + pgvector · Angular Widget_

- Vector-based semantic search
- GDPR-compliant design
- Multi-tenant architecture
- Confidence-based escalation
- Embeddable Angular widget

---

### **MainStream**
Inclusive running app focused on consistency, everyday motivation, and accessible challenges — not elite performance.  
_Angular 20 (Standalone) · Spring Boot 3.3 · PostgreSQL/MySQL · Map/GPX Integration_

- Consistency goals (daily/weekly running habits)
- Waypoint missions unlocking specific locations
- Time-based challenges (sunrise runs, after-work loops)
- Participation-focused gamification
- GPX import/export and map-based route visualization
- Mobile-first UI design

---

### **QuizMasTime**
Digital Advent calendar quiz for children (ages 6–10).  
_Angular 20 + Angular Material · Spring Boot Backend_

- Age-adaptive question sets
- Unlockable daily quiz challenges
- Lightweight seasonal experience

---

### **FlohMarket Platform**
Community marketplace with events, Google Maps integration and JWT security.  
_Angular 18 · Angular Material · Spring Boot 3.3 · MySQL_

- User and stand management
- District-based search and event pages
- Map markers using Google Maps
- Authentication with JWT + HttpInterceptor

---

### **Raspberry Pi + Camera Inventory System**
Barcode scanner for household inventory and dynamic shopping lists.  
_ESP32 / Raspberry Pi · Spring Boot · Angular_

- Real-time barcode recognition
- Lightweight REST API
- Automatic list generation

---

## Tech Stack

**Backend:** Java 21 · Spring Boot 3.3 · JPA/Hibernate · Liquibase · Flyway · Lombok · MapStruct · OpenAPI · Apache POI  
**AI/ML:** LangChain4j · OpenAI GPT-4 · Embeddings · RAG  
**Frontend:** Angular 17–20 (Standalone) · Angular Material · TypeScript 5 · FlexLayout · SCSS  
**IoT/Embedded:** ESP32 · PlatformIO · NimBLE · ArduinoJson · FTMS Protocol · BLE  
**Infrastructure:** MySQL · PostgreSQL + pgvector · SQLite · Railway · Netlify · Docker  
**Security:** JWT · HttpInterceptor · ProfileService · Multi-Tenancy  
**APIs / Libraries:** Google Maps · OpenAI API · REST · sessionStorage  
**Tools:** IntelliJ IDEA · GitHub Actions · Docker · Maven · PlatformIO  

---

## Architecture & Patterns

- Adaptive training feedback loops (performance deviation model)
- RAG-based LLM applications using vector similarity search
- Microservices and REST communication
- Modular IoT firmware with thread-safe status management
- BLE protocol implementation (FTMS standard)
- Custom null-caching strategy to reduce redundant service calls
- Thread pool for long-running background tasks
- Header-based multi-tenant architecture
- Watchdog timer optimization for embedded systems

---

## Highlighted Repositories

- **pacr** — Adaptive performance-driven running intelligence platform
- **household-manager** — Household utility tracking with readings and cost insights
- **treadmill-scanner** — ESP32 BLE system for treadmill data extraction
- **chatq-assist** — AI-powered FAQ chatbot system
- **mainstream** — Inclusive running app with everyday challenges
- **quizmastime** — Digital Advent quiz for children
- **flow-market** — Marketplace platform for community flea markets
- **rpi-inventory** — Barcode scanner system using ESP32 / Raspberry Pi

---

## Writing & Topics

- Java & Spring Boot best practices
- Adaptive training algorithms & performance modeling
- LLM integration & semantic search systems
- Angular standalone architecture patterns
- IoT & embedded systems development (ESP32, BLE)
- Fitness equipment protocols (FTMS)
- Developer experience & error handling
- Urban mobility and infrastructure
- IoT, Home Assistant, 3D printing
- Vegan cooking and recipe experiments

---

## Contact

- [LinkedIn](https://www.linkedin.com/in/benedikt-lind-5970242a1/)
- [Website](https://blindworks.github.io)

---

<p align="center">
  <img alt="Java" src="https://img.shields.io/badge/Java-21-informational?logo=openjdk&color=ED8B00" />
  <img alt="Spring Boot" src="https://img.shields.io/badge/Spring%20Boot-3.3-informational?logo=springboot&color=6DB33F" />
  <img alt="Angular" src="https://img.shields.io/badge/Angular-20-informational?logo=angular&color=DD0031" />
  <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-5-informational?logo=typescript&color=3178C6" />
  <img alt="ESP32" src="https://img.shields.io/badge/ESP32-IoT-informational?logo=espressif&color=E7352C" />
  <img alt="PostgreSQL" src="https://img.shields.io/badge/PostgreSQL-16-informational?logo=postgresql&color=336791" />
  <img alt="MySQL" src="https://img.shields.io/badge/MySQL-8-informational?logo=mysql&color=005C84" />
  <img alt="Docker" src="https://img.shields.io/badge/Docker-Enabled-informational?logo=docker&color=2496ED" />
  <img alt="OpenAI" src="https://img.shields.io/badge/OpenAI-GPT--4-informational?logo=openai&color=412991" />
  <img alt="PACR" src="https://img.shields.io/badge/PACR-Adaptive%20Running-informational?color=7A3FF2" />
</p>
