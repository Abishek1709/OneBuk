# Future Implementation Plan: Companion (F01) - Phase 2+

This document outlines the architectural needs and feature expansions for the AI Companion as the OneBuk OS matures.

## 1. Emotion & Tone Synchronization
- **Need:** The AI should not have a static personality.
- **Plan:** Implement a "Personality Matrix" that maps learner narrative traits (e.g., "high-anxiety," "competitive," "visual-learner") to specific LLM tone instructions (e.g., "Nurturing," "Stern," "Descriptive").

## 2. Inline Multi-Modal Interventions
- **Need:** Transitioning to a separate page for Simulations (F03) or Math (F17) breaks the "Flow State."
- **Plan:** Allow the Companion to emit "Action Payloads" that the frontend can render as mini-simulations or scratchpads directly inside the chat bubbles.

## 3. Real-time Mesh-Network Orchestration
- **Need:** Peer learning (F13) happens in silos.
- **Plan:** Use the local mesh network to broadcast "Knowledge Requests." If Student A is stuck on a node that Student B has marked as "Green" (Mastered), the Companion should proactively suggest a Peer Tutoring session.

## 4. Predictive Misconception Prevention
- **Need:** Current detection is reactive.
- **Plan:** Train/Fine-tune a small local model to predict common failure patterns by analyzing the path taken through the Brain Map across the student population.

## 5. Haptic & Audio Feedback Loops
- **Need:** Deeper immersion for Voice Mode (F10).
- **Plan:** Integrate haptic triggers for device-side vibrations when the student reaches a "Mastery Breakthrough" or completes a "Formula Forge" derivation correctly.
