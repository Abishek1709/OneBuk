export const features = [
  // CORE LEARNING
  { 
    id: 'f01', 
    name: 'Companion', 
    desc: 'Proactive AI', 
    appRoute: '/diagnostic', 
    icon: '🤖', 
    category: 'Core Learning', 
    color: 'linear-gradient(135deg, #FF9A9E 0%, #FECFEF 100%)', 
    ready: true,
    longDescription: 'The Proactive AI Companion monitors your confusion in real-time, proactively reaching out to offer hints and Socratic guidance when it detects you are struggling.',
    benefits: ['Real-time confusion detection', 'Socratic question guidance', 'Empathic dialogue system']
  },
  { 
    id: 'f02', 
    name: 'PDF Brain', 
    desc: 'Ingest Textbooks', 
    appRoute: '/ingest', 
    icon: '📚', 
    category: 'Core Learning', 
    color: 'linear-gradient(135deg, #a18cd1 0%, #fbc2eb 100%)', 
    ready: true,
    longDescription: 'Upload your class textbooks and let the AI extract every concept, relationship, and learning objective, instantly transforming static text into an interactive knowledge map.',
    benefits: ['Automated knowledge extraction', 'Dependency mapping', 'Generates quizzes automatically']
  },
  { 
    id: 'f07', 
    name: 'Brain Map', 
    desc: 'Mastery Graph', 
    appRoute: '/graph', 
    icon: '🧠', 
    category: 'Core Learning', 
    color: 'linear-gradient(135deg, #84fab0 0%, #8fd3f4 100%)', 
    ready: true,
    longDescription: 'Visualize your entire curriculum as a connected constellation of nodes. Watch nodes light up as you master them, showing you exactly what to learn next.',
    benefits: ['Visual progression tracking', 'Prerequisite pathfinding', 'Dynamic difficulty scaling']
  },
  { 
    id: 'f09', 
    name: 'Exam Coach', 
    desc: 'Targeted Prep', 
    appRoute: '/prep', 
    icon: '📈', 
    category: 'Core Learning', 
    color: 'linear-gradient(135deg, #fccb90 0%, #d57eeb 100%)', 
    ready: false,
    longDescription: 'A rigorous, targeted exam preparation coach that identifies your weakest concepts and builds intense micro-sessions to ensure you are ready for test day.',
    benefits: ['Weakness targeting', 'Timed pressure drills', 'Misconception resolution']
  },
  { 
    id: 'f19', 
    name: 'Time Machine', 
    desc: 'Progress History', 
    appRoute: '/timeline', 
    icon: '⏳', 
    category: 'Core Learning', 
    color: 'linear-gradient(135deg, #e0c3fc 0%, #8ec5fc 100%)', 
    ready: false,
    longDescription: 'Review your entire learning journey. Travel back in time to see exactly how you solved a difficult problem last month, reinforcing long-term memory retention.',
    benefits: ['Spaced repetition review', 'Confidence building history', 'Session playback']
  },
  
  // EXPLORATION & CREATION
  { 
    id: 'f03', 
    name: 'Sim Lab', 
    desc: 'Physics Models', 
    appRoute: '/simulate/stimulation', 
    icon: '🔬', 
    category: 'Explore', 
    color: 'linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)', 
    ready: true,
    longDescription: 'An interactive sandbox where textbook theories come to life. Adjust variables like gravity, mass, and time, and watch the physics engines simulate the results in real-time.',
    benefits: ['Dynamic schema generation', 'Real-time variable manipulation', 'Supports math & physics']
  },
  { 
    id: 'f08', 
    name: 'Story Mode', 
    desc: 'Narrative Learning', 
    appRoute: '/story', 
    icon: '📖', 
    category: 'Explore', 
    color: 'linear-gradient(135deg, #43e97b 0%, #38f9d7 100%)', 
    ready: false,
    longDescription: 'Turns dry textbook facts into immersive, choose-your-own-adventure narratives where you must apply academic concepts to solve story-driven challenges.',
    benefits: ['High emotional engagement', 'Contextual learning', 'Decision-based branching']
  },
  { 
    id: 'f17', 
    name: 'Formula Forge', 
    desc: 'Interactive Math', 
    appRoute: '/formula', 
    icon: '🧮', 
    category: 'Explore', 
    color: 'linear-gradient(135deg, #fa709a 0%, #fee140 100%)', 
    ready: false,
    longDescription: 'A digital scratchpad that helps you derive complex mathematical formulas step-by-step, catching algebraic mistakes before they derail your entire solution.',
    benefits: ['Step-by-step verification', 'Visual equation balancing', 'Immediate error correction']
  },
  { 
    id: 'f20', 
    name: 'Curiosity', 
    desc: 'Off-syllabus', 
    appRoute: '/curiosity', 
    icon: '❓', 
    category: 'Explore', 
    color: 'linear-gradient(135deg, #30cfd0 0%, #330867 100%)', 
    ready: false,
    longDescription: 'Explore topics completely outside of your school syllabus. A safe space to ask big, weird questions about the universe and get scientifically accurate answers.',
    benefits: ['Self-directed exploration', 'No grading pressure', 'Expands worldview']
  },
  { 
    id: 'f04', 
    name: 'Writing Shop', 
    desc: 'AI Partner', 
    appRoute: '/writing', 
    icon: '✍️', 
    category: 'Explore', 
    color: 'linear-gradient(135deg, #fdfbfb 0%, #ebedee 100%)', 
    ready: false,
    longDescription: 'An AI writing partner that helps brainstorm, structure, and refine essays. It does not write the essay for you, but acts as a ruthless editor to sharpen your voice.',
    benefits: ['Structural feedback', 'Tone & voice analysis', 'Anti-plagiarism ethics']
  },

  // COMMUNITY
  { 
    id: 'f05', 
    name: 'Arena', 
    desc: '1v1 Battles', 
    appRoute: '/arena', 
    icon: '⚔️', 
    category: 'Community', 
    color: 'linear-gradient(135deg, #f83600 0%, #f9d423 100%)', 
    ready: true,
    longDescription: 'Enter the Challenge Arena to test your knowledge against the recorded "Ghosts" of your peers. Climb the global leaderboard and earn Arena Points.',
    benefits: ['Asynchronous multiplayer', 'Dynamic AI question generation', 'Global leaderboards']
  },
  { 
    id: 'f06', 
    name: 'Talent Stage', 
    desc: 'Showcase', 
    appRoute: '/stage', 
    icon: '🌟', 
    category: 'Community', 
    color: 'linear-gradient(135deg, #ff0844 0%, #ffb199 100%)', 
    ready: false,
    longDescription: 'A platform to share your most creative projects, essays, or code with the entire school network, receiving constructive feedback and peer validation.',
    benefits: ['Peer recognition', 'Portfolio building', 'Constructive critique']
  },
  { 
    id: 'f13', 
    name: 'Peer Tutor', 
    desc: 'Match & Learn', 
    appRoute: '/peer-tutor', 
    icon: '🤝', 
    category: 'Community', 
    color: 'linear-gradient(135deg, #96fbc4 0%, #f9f586 100%)', 
    ready: false,
    longDescription: 'The AI analyzes the mastery graph to pair struggling students with peers who recently mastered that exact concept, facilitating offline peer-to-peer tutoring.',
    benefits: ['Algorithmic matchmaking', 'Builds empathy', 'Reinforces learning by teaching']
  },
  { 
    id: 'f18', 
    name: 'Debate Club', 
    desc: 'AI Moderated', 
    appRoute: '/debate', 
    icon: '⚖️', 
    category: 'Community', 
    color: 'linear-gradient(135deg, #cd9cf2 0%, #f6f3ff 100%)', 
    ready: false,
    longDescription: 'Engage in structured debates on historical or scientific topics. The AI acts as an impartial moderator, fact-checking claims and awarding points for logical consistency.',
    benefits: ['Critical thinking', 'Logical structuring', 'Impartial fact-checking']
  },

  // ACCESSIBILITY & ENGAGEMENT
  { 
    id: 'f10', 
    name: 'Voice Mode', 
    desc: 'Speech interface', 
    appRoute: '/voice', 
    icon: '🎤', 
    category: 'Accessibility', 
    color: 'linear-gradient(135deg, #a8edea 0%, #fed6e3 100%)', 
    ready: false,
    longDescription: 'Interact with the entire OneBuk OS completely hands-free using advanced speech recognition, ideal for auditory learners or those with visual impairments.',
    benefits: ['Hands-free operation', 'Auditory learning', 'Accessibility compliance']
  },
  { 
    id: 'f14', 
    name: 'Translator', 
    desc: 'Local Language', 
    appRoute: '/translate', 
    icon: '🌐', 
    category: 'Accessibility', 
    color: 'linear-gradient(135deg, #89f7fe 0%, #66a6ff 100%)', 
    ready: false,
    longDescription: 'Instantly translates complex academic concepts into your native local dialect using state-of-the-art offline translation models (like IndicTrans2).',
    benefits: ['Breaks language barriers', 'Preserves cultural context', 'Fully offline capability']
  },
  { 
    id: 'f22', 
    name: 'Mindful Pause', 
    desc: 'Emotional Reset', 
    appRoute: '/pause', 
    icon: '🧘', 
    category: 'Accessibility', 
    color: 'linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%)', 
    ready: false,
    longDescription: 'When the AI detects high levels of cognitive load or frustration, it recommends brief, guided breathing exercises to reset your emotional state.',
    benefits: ['Stress reduction', 'Cognitive reset', 'Emotional intelligence']
  },
  { 
    id: 'f11', 
    name: 'Daily Spark', 
    desc: 'Morning Idea', 
    appRoute: '/spark', 
    icon: '⚡', 
    category: 'Accessibility', 
    color: 'linear-gradient(135deg, #f6d365 0%, #fda085 100%)', 
    ready: false,
    longDescription: 'A bite-sized, fascinating intellectual concept delivered every morning to kickstart your brain and inspire curiosity before formal lessons begin.',
    benefits: ['Habit building', 'Low friction learning', 'Inspirational content']
  },
  { 
    id: 'f16', 
    name: 'Game Library', 
    desc: 'Play to learn', 
    appRoute: '/games', 
    icon: '🎮', 
    category: 'Accessibility', 
    color: 'linear-gradient(135deg, #13547a 0%, #80d0c7 100%)', 
    ready: false,
    longDescription: 'A collection of educational mini-games that disguise rote memorization (like vocabulary or multiplication tables) as highly addictive arcade mechanics.',
    benefits: ['High replayability', 'Gamified memorization', 'Low stakes practice']
  },

  // TEACHER & INFRA
  { 
    id: 'f15', 
    name: 'Command', 
    desc: 'Dashboard', 
    appRoute: '/admin', 
    icon: '👨‍🏫', 
    category: 'System', 
    color: 'linear-gradient(135deg, #ff758c 0%, #ff7eb3 100%)', 
    ready: true,
    longDescription: 'The central hub for educators to monitor classroom progression, identify bottleneck concepts that multiple students are struggling with, and deploy interventions.',
    benefits: ['Class-wide analytics', 'Bottleneck detection', 'Curriculum management']
  },
  { 
    id: 'f23', 
    name: 'Class Radio', 
    desc: 'Broadcasts', 
    appRoute: '/radio', 
    icon: '📻', 
    category: 'System', 
    color: 'linear-gradient(135deg, #b224ef 0%, #7579ff 100%)', 
    ready: false,
    longDescription: 'Allows the teacher to broadcast announcements, assignments, or "Concept of the Day" directly to all student devices across the local mesh network.',
    benefits: ['Mesh network broadcasting', 'Instant announcements', 'Zero-internet required']
  },
  { 
    id: 'f12', 
    name: 'Parent View', 
    desc: 'Daily Digest', 
    appRoute: '/parent', 
    icon: '👨‍👩‍👧', 
    category: 'System', 
    color: 'linear-gradient(135deg, #c471f5 0%, #fa71cd 100%)', 
    ready: false,
    longDescription: 'Generates an easy-to-read, AI-summarized weekly report for parents, highlighting their child’s efforts, struggles, and specific topics to discuss at home.',
    benefits: ['Parental engagement', 'Plain-language summaries', 'Actionable advice']
  },
  { 
    id: 'f21', 
    name: 'Update Engine', 
    desc: 'Offline Sync', 
    appRoute: '/system', 
    icon: '⚙️', 
    category: 'System', 
    color: 'linear-gradient(135deg, #8e9eab 0%, #eef2f3 100%)', 
    ready: false,
    longDescription: 'The core infrastructure that manages peer-to-peer syncing of the Knowledge Graph and Database when devices come into contact, ensuring no one is left behind.',
    benefits: ['Sneakernet syncing', 'Data integrity', 'Zero-internet required']
  }
];
