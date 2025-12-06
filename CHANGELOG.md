# Changelog

All notable changes to the Learning Resource Curation System will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2025-12-06

### Added
- **Actor 1: URL Generator**
  - Perplexity Sonar Reasoning Pro integration via OpenRouter
  - Domain filtering for 6 educational platforms (Coursera, Udemy, freeCodeCamp, Medium, YouTube, RealPython)
  - Retry logic with exponential backoff
  - Fallback to alternative AI models
  - Comprehensive input/output schemas

- **Actor 2: Content Validator + Scraper**
  - HTTP validation (status, content-type, size)
  - Content validation (word count, structure)
  - Platform-specific scrapers for all 6 platforms:
    - Coursera: Course metadata, pricing, duration, instructor, ratings
    - Udemy: Course details, pricing, ratings, video detection
    - freeCodeCamp: Article structure, video embeds, reading time
    - Medium: Article metadata, paywall detection, author info
    - YouTube: Video metadata, duration, views, channel info
    - RealPython: Tutorial structure, difficulty levels, pricing
  - Pricing detector with platform-specific logic
  - Format classifier (video, text, interactive, quiz detection)
  - Rule-based quality scorer (0-100 scale)
  - LLM quality assessor using OpenRouter (GPT-4o-mini default)
  - Combined quality scoring (60% rule-based, 40% LLM)

- **Actor Chaining**
  - Automatic chaining: Actor 2 can call Actor 1 internally with topics input
  - Manual chaining: Actor 2 can read from Actor 1's dataset ID
  - Support for direct URL input as alternative

- **Infrastructure**
  - Camoufox browser integration for stealth scraping
  - Configurable concurrency and timeouts
  - Rate limiting with pre-navigation delays
  - Error handling with detailed logging
  - Comprehensive dataset schemas with table views

- **Documentation**
  - PRD.md with complete specifications
  - ARCHITECTURE.md with data flow diagrams
  - Platform analysis and scraping patterns
  - README files for both actors

### Technical Details
- Python 3.12 runtime
- Crawlee + Playwright + Camoufox for scraping
- Apify SDK for Actor development
- OpenRouter integration for AI-powered features
- Modular architecture with reusable components

---

## Template for Future Entries

```
## [Version] - YYYY-MM-DD

### Added
- New feature description

### Changed
- Modified functionality description

### Fixed
- Bug fix description
```

