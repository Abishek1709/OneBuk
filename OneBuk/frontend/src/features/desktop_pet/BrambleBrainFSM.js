import { BrambleLocomotion } from './BrambleLocomotion.js';

/**
 * BrambleBrainFSM - Autonomous Cognitive Core & Drive Engine for Bramble
 * Implements 6 internal physiological drives, the Proactivity Gate (I_score),
 * and dynamic state transitions.
 */

export const PetState = {
  IDLE: 'IDLE',
  WALKING: 'WALKING',
  FLYING: 'FLYING',
  PERCH_WINDOW: 'PERCH_WINDOW',
  CHASE_CURSOR: 'CHASE_CURSOR',
  DRINK_WATER: 'DRINK_WATER',
  STRETCH: 'STRETCH',
  HEAT_PANIC: 'HEAT_PANIC',
  NAP: 'NAP',
  DANGLING: 'DANGLING',
  CELEBRATE: 'CELEBRATE'
};

export const PetMood = {
  HAPPY: 'HAPPY',
  COZY: 'COZY',
  PLAYFUL: 'PLAYFUL',
  PROUD: 'PROUD',
  CONCERNED: 'CONCERNED',
  TIRED: 'TIRED'
};

export const SCIENCE_FACTS = [
  {
    topic: 'Electrical Physics',
    text: 'In a copper wire, individual electrons drift slower than a garden snail (~0.1 mm/s)! The electromagnetic field wave travels near the speed of light!',
    icon: '⚡'
  },
  {
    topic: 'Ray Optics',
    text: 'Snell\'s Law dictates that light refracts towards the normal in denser media. At angles beyond the critical angle, total internal reflection traps 100% of the light!',
    icon: '🔭'
  },
  {
    topic: 'Chemical Kinetics',
    text: 'According to Arrhenius, higher thermal energy boosts particle velocities exponentially so more collisions exceed the activation energy barrier!',
    icon: '🧪'
  },
  {
    topic: 'Electromagnetism',
    text: 'A soft iron core multiplies the magnetic field strength of a solenoid by up to 250 times by aligning molecular magnetic domains!',
    icon: '🧲'
  },
  {
    topic: 'Brain & Hydration',
    text: 'Your brain is ~75% water. Drinking a single glass of water right now boosts neuronal processing speed by up to 14%!',
    icon: '💧'
  },
  {
    topic: 'Vision & Ergonomics',
    text: 'Practice the 20-20-20 rule! Every 20 minutes, look at an object 20 feet away for 20 seconds to relax your eye ciliary muscles.',
    icon: '👀'
  },
  {
    topic: 'Thermal Energy',
    text: 'A light bulb filament reaches over 2,500°C! Tungsten is used because its melting point is an astonishing 3,422°C (6,192°F).',
    icon: '🔥'
  },
  {
    topic: 'Circuits in Nature',
    text: 'Electric eels can generate a surge of up to 860 volts using thousands of stacked electrocyte cells arranged in series, just like batteries!',
    icon: '🔋'
  },
  {
    topic: 'Cosmic Trivia',
    text: 'A lightning strike generates temperatures around 30,000 Kelvin—five times hotter than the surface of the Sun!',
    icon: '☀️'
  },
  {
    topic: 'Memory & Posture',
    text: 'Sitting upright with open shoulders increases oxygen flow to your lungs by 30%, which significantly sharpens long-term memory retention.',
    icon: '🧘'
  },
  {
    topic: 'Semiconductors',
    text: 'Modern microprocessors have transistors measured in nanometers—a single human strand of hair is roughly 80,000 nanometers wide!',
    icon: '💻'
  }
];

export class BrambleBrainFSM {
  constructor(bounds = { width: 1200, height: 800 }) {
    this.bounds = bounds;
    this.locomotion = new BrambleLocomotion(bounds);

    this.state = PetState.IDLE;
    this.mood = PetMood.HAPPY;

    // 6 Dynamic Internal Drives (0 - 100)
    this.drives = {
      energy: 85,          // Depletes with flight, restored with naps
      mood: 90,            // Boosted by petting, achievements, hydration
      curiosity: 60,       // Prompts exploration & asking science trivia
      sociability: 70,     // Drives proximity to user and chatter
      thermalLoad: 25,     // Mirrors CPU load (>75 triggers fan panic)
      friendshipBond: 40   // Progressively accumulated bond
    };

    // Autonomous Action Timers (in seconds)
    this.stateTimer = 0;
    this.idleDuration = 0;
    this.hydrationTimer = 0;
    this.hydrationInterval = 1800; // 30 mins
    this.eyeStrainTimer = 0;
    this.eyeStrainInterval = 1200; // 20 mins (20-20-20 rule)
    this.factTimer = 0;
    this.factInterval = 600;      // 10 mins

    // User Interaction & Cadence Monitoring
    this.lastInputTime = performance.now();
    this.inputCadence = 0; // keystroke / click velocity (0: idle, 1: high focus)
    this.breakAcceptanceRate = 0.8; // User receptivity history
    this.roamMode = 'FREE'; // 'FREE' or 'TASKBAR'

    // Active Speech Bubble
    this.activeSpeech = null;
    this.speechDuration = 0;

    // Interactive Metrics
    this.petCount = 0;
    this.waterCount = 0;
    this.stretchCount = 0;
    this.isDragged = false;
  }

  setBounds(width, height) {
    this.bounds = { width, height };
    this.locomotion.setBounds(width, height);
  }

  // Accessors for coordinates mapped to locomotion
  get pos() {
    return this.locomotion.pos;
  }

  set pos(p) {
    this.locomotion.pos = { ...p };
  }

  get targetPos() {
    return this.locomotion.targetPos;
  }

  set targetPos(p) {
    this.locomotion.targetPos = { ...p };
  }

  get vel() {
    return this.locomotion.vel;
  }

  get rot() {
    return this.locomotion.rot;
  }

  get facing() {
    return this.locomotion.facing;
  }

  say(text, duration = 6.0, icon = '💬') {
    this.activeSpeech = { text, icon };
    this.speechDuration = duration;
  }

  setTopicFocus(topic = '') {
    this.activeTopic = topic;
    const t = (topic || '').toLowerCase();
    if (t.includes('optic')) {
      this.say("Prism spectacles engaged! Let's explore refraction and ray traces!", 5.0, '🔭');
    } else if (t.includes('chem') || t.includes('reaction')) {
      this.say("Lab safety visor on! Ready to observe Arrhenius particle collisions!", 5.0, '🧪');
    } else if (t.includes('magnet')) {
      this.say("Magnetic flux detector calibrated! Let's examine solenoid field lines!", 5.0, '🧲');
    } else {
      this.say("Circuit spark rig charged! Time to master Ohm's law and current flows!", 5.0, '⚡');
    }
  }

  /**
   * Proactivity Calculus:
   * I_score = w_u * Urgency - w_c * InterruptionCost + w_r * Receptivity
   * Decides whether to pop a vocal dialog or stay ambiently silent.
   */
  evaluateInterruptionScore(urgency = 0.5) {
    const wu = 0.5;
    const wc = 0.35;
    const wr = 0.15;

    // Interruption cost is high if user is typing rapidly or deeply engaged
    const interruptionCost = this.inputCadence > 0.6 ? 0.85 : (this.idleDuration > 15 ? 0.1 : 0.4);
    const receptivity = this.breakAcceptanceRate;

    const score = wu * urgency - wc * interruptionCost + wr * receptivity;
    return score;
  }

  step(dt, mousePos = { x: 0, y: 0 }, userActive = true) {
    this.stateTimer += dt;
    this.hydrationTimer += dt;
    this.eyeStrainTimer += dt;
    this.factTimer += dt;

    // Update drives over time
    this.decayDrives(dt);

    if (userActive) {
      this.idleDuration = 0;
      this.lastInputTime = performance.now();
      if (this.state === PetState.NAP && this.stateTimer > 4) {
        this.wakeUp();
      }
    } else {
      this.idleDuration += dt;
      // Auto donut-nap after 2.5 minutes of complete inactivity
      if (this.idleDuration > 150 && this.state !== PetState.NAP && !this.isDragged) {
        this.transitionTo(PetState.NAP);
        this.say('zZz... Taking a cozy moss donut-nap...', 4.5, '💤');
      }
    }

    // Speech countdown
    if (this.speechDuration > 0) {
      this.speechDuration -= dt;
      if (this.speechDuration <= 0) {
        this.activeSpeech = null;
      }
    }

    // High thermal check
    if (this.drives.thermalLoad > 78 && this.state !== PetState.HEAT_PANIC && !this.isDragged) {
      this.triggerHeatPanic();
      return;
    }

    // Wellness schedules with Proactivity Gate evaluation
    if (this.hydrationTimer > this.hydrationInterval && !this.isDragged) {
      const iScore = this.evaluateInterruptionScore(0.8);
      if (iScore >= 0.4) {
        this.triggerHydration();
      }
    } else if (this.eyeStrainTimer > this.eyeStrainInterval && !this.isDragged) {
      const iScore = this.evaluateInterruptionScore(0.7);
      if (iScore >= 0.4) {
        this.triggerStretch();
      }
    } else if (this.factTimer > this.factInterval && this.state === PetState.IDLE) {
      const iScore = this.evaluateInterruptionScore(0.35);
      if (iScore >= 0.45) {
        this.triggerRandomFact();
      }
    }

    // State machine updates
    if (!this.isDragged) {
      this.updateStateLogic(dt, mousePos);
      this.locomotion.update(dt, this.state, this.isDragged);
    }
  }

  decayDrives(dt) {
    // Energy depletes during flight, recharges during nap
    if (this.state === PetState.FLYING) {
      this.drives.energy = Math.max(10, this.drives.energy - dt * 0.4);
    } else if (this.state === PetState.NAP) {
      this.drives.energy = Math.min(100, this.drives.energy + dt * 0.8);
    }

    // Curiosity gently rises when idle
    if (this.state === PetState.IDLE) {
      this.drives.curiosity = Math.min(100, this.drives.curiosity + dt * 0.1);
    }
  }

  updateStateLogic(dt, mousePos) {
    switch (this.state) {
      case PetState.IDLE:
        if (this.stateTimer > (3.5 + Math.random() * 4.0)) {
          this.pickAutonomousAction();
        }
        break;

      case PetState.FLYING:
        // When flight path finishes, transition to perch or idle
        if (!this.locomotion.isFlying) {
          const isNearTop = this.locomotion.pos.y < 120;
          this.transitionTo(isNearTop ? PetState.PERCH_WINDOW : PetState.IDLE);
        }
        break;

      case PetState.PERCH_WINDOW:
        if (this.stateTimer > (6.0 + Math.random() * 8.0)) {
          // Fly down back to taskbar or waddle
          this.flyToTaskbar();
        }
        break;

      case PetState.WALKING:
        if (this.stateTimer > (5.0 + Math.random() * 5.0)) {
          this.transitionTo(PetState.IDLE);
        }
        break;

      case PetState.DRINK_WATER:
        if (this.stateTimer > 5.5) {
          this.waterCount++;
          this.drives.mood = Math.min(100, this.drives.mood + 10);
          this.drives.energy = Math.min(100, this.drives.energy + 8);
          this.hydrationTimer = 0;
          this.say('Ahhh! Refreshing! Brain hydrated and energized!', 4.5, '💧');
          this.transitionTo(PetState.IDLE);
        }
        break;

      case PetState.STRETCH:
        if (this.stateTimer > 5.0) {
          this.stretchCount++;
          this.eyeStrainTimer = 0;
          this.drives.mood = Math.min(100, this.drives.mood + 6);
          this.say('Wings stretched, eyes rested! Back to work!', 4.0, '✨');
          this.transitionTo(PetState.IDLE);
        }
        break;

      case PetState.HEAT_PANIC:
        if (this.stateTimer > 7.0) {
          this.drives.thermalLoad = Math.max(30, this.drives.thermalLoad - 25);
          this.transitionTo(PetState.IDLE);
        }
        break;

      case PetState.CELEBRATE:
        if (this.stateTimer > 4.5) {
          this.transitionTo(PetState.IDLE);
        }
        break;

      case PetState.CHASE_CURSOR:
        if (this.stateTimer > 4.0) {
          this.transitionTo(PetState.IDLE);
        }
        break;

      case PetState.NAP:
        // Handled by user activity wakeup
        break;

      default:
        break;
    }
  }

  pickAutonomousAction() {
    // If energy is low, prefer a quick rest
    if (this.drives.energy < 25 && this.state !== PetState.NAP) {
      this.transitionTo(PetState.NAP);
      this.say('Low energy... Curling up for a 2-minute power nap...', 4.0, '💤');
      return;
    }

    const r = Math.random();
    if (r < 0.35 && this.roamMode === 'FREE') {
      // Pick attractive landmark and take flight
      const landmark = this.locomotion.pickRandomPerchLandmark();
      this.locomotion.startFlightTo(landmark.x, landmark.y, landmark.z, 2.8 + Math.random());
      this.transitionTo(PetState.FLYING);
    } else if (r < 0.65) {
      // Waddle along taskbar
      this.locomotion.walkDirection = Math.random() > 0.5 ? 1 : -1;
      this.transitionTo(PetState.WALKING);
    } else if (r < 0.85) {
      // Curious idle stretch or observation
      this.transitionTo(PetState.IDLE);
    } else {
      // Ask or share science fact
      this.triggerRandomFact();
    }
  }

  toggleRoamMode() {
    this.roamMode = this.roamMode === 'FREE' ? 'TASKBAR' : 'FREE';
    if (this.roamMode === 'TASKBAR' && this.locomotion.pos.y < this.bounds.height - 150) {
      this.flyToTaskbar();
    }
    return this.roamMode;
  }

  transitionTo(newState) {
    this.state = newState;
    this.stateTimer = 0;
  }

  flyToTaskbar() {
    const targetX = this.bounds.width * (0.2 + Math.random() * 0.6);
    const targetY = this.bounds.height - 75;
    this.locomotion.startFlightTo(targetX, targetY, 0, 2.5);
    this.transitionTo(PetState.FLYING);
  }

  wakeUp() {
    this.transitionTo(PetState.IDLE);
    this.say('*Yawn* Bramble is awake and ready to explore!', 3.5, '☀️');
  }

  pet() {
    this.petCount++;
    this.drives.mood = Math.min(100, this.drives.mood + 12);
    this.drives.friendshipBond = Math.min(100, this.drives.friendshipBond + 4);
    this.say('*Purrrrrrr!* Bramble loves gentle head scratches!', 3.5, '❤️');
  }

  triggerHydration() {
    this.transitionTo(PetState.DRINK_WATER);
    this.say('Glug glug! Hydration check! Grab your water bottle!', 5.0, '💧');
  }

  triggerStretch() {
    this.transitionTo(PetState.STRETCH);
    this.say('20-20-20 Rule! Look 20 feet away & stretch your wings!', 5.0, '👀');
  }

  triggerHeatPanic() {
    this.transitionTo(PetState.HEAT_PANIC);
    this.say('Whew! CPU is running sizzling hot! Fanning the system!', 6.0, '🔥');
  }

  triggerCelebration(reason = 'Great progress!') {
    this.transitionTo(PetState.CELEBRATE);
    this.drives.mood = 100;
    this.say(`🎉 ${reason} Toasting a celebration marshmallow!`, 4.5, '🍡');
  }

  triggerRandomFact() {
    this.factTimer = 0;
    const fact = SCIENCE_FACTS[Math.floor(Math.random() * SCIENCE_FACTS.length)];
    this.say(`[${fact.topic}] ${fact.text}`, 7.5, fact.icon);
  }

  handleCircuitBurnout() {
    this.say('⚡ P = V²/R! High current blew the branch fuse! Bramble sneezed a smoke puff!', 5.5, '💥');
    this.drives.curiosity = Math.min(100, this.drives.curiosity + 20);
  }

  handleCircuitSuccess() {
    this.triggerCelebration('Circuit closed and power flow balanced!');
  }

  startDrag(x, y) {
    this.isDragged = true;
    this.transitionTo(PetState.DANGLING);
    this.locomotion.isFlying = false;
    this.locomotion.isFalling = false;
    this.locomotion.pos.x = x;
    this.locomotion.pos.y = y;
    this.lastDragVel = { x: 0, y: 0 };
  }

  updateDrag(x, y) {
    if (this.isDragged) {
      const prevX = this.locomotion.pos.x;
      const prevY = this.locomotion.pos.y;
      this.locomotion.pos.x = x;
      this.locomotion.pos.y = y;
      this.lastDragVel = { x: (x - prevX) * 25, y: (y - prevY) * 25 };
    }
  }

  endDrag() {
    this.isDragged = false;
    this.transitionTo(PetState.IDLE);
    const vx = this.lastDragVel?.x || 0;
    const vy = this.lastDragVel?.y || 0;
    this.locomotion.startGravityDrop(vx, vy);
  }
}

