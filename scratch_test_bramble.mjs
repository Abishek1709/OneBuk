import { BrambleLocomotion } from './OneBuk/frontend/src/features/desktop_pet/BrambleLocomotion.js';
import { BrambleBrainFSM, PetState, PetMood } from './OneBuk/frontend/src/features/desktop_pet/BrambleBrainFSM.js';
import { BrambleWellnessService } from './OneBuk/frontend/src/features/desktop_pet/BrambleWellnessService.js';

console.log('--- RUNNING BRAMBLE COMPANION TEST SUITE ---');

let passed = 0;
let total = 0;

function assert(condition, testName) {
  total++;
  if (condition) {
    console.log(`✓ PASS: ${testName}`);
    passed++;
  } else {
    console.error(`✗ FAIL: ${testName}`);
    process.exitCode = 1;
  }
}

// 1. Test FSM Initialization & Drives
const fsm = new BrambleBrainFSM({ width: 1400, height: 900 });
assert(fsm.state === PetState.IDLE, 'Initial state is IDLE');
assert(fsm.mood === PetMood.HAPPY, 'Initial mood is HAPPY');
assert(fsm.drives.energy === 85, 'Initial energy is 85');
assert(fsm.drives.mood === 90, 'Initial mood drive is 90');
assert(fsm.drives.friendshipBond === 40, 'Initial friendship bond is 40');
assert(fsm.roamMode === 'FREE', 'Initial roam mode is FREE');

// 2. Test Petting Interaction
fsm.pet();
assert(fsm.petCount === 1, 'Pet count incremented to 1');
assert(fsm.drives.mood === 100, 'Mood boosted to 100 by petting');
assert(fsm.drives.friendshipBond === 44, 'Friendship bond increased');
assert(fsm.activeSpeech !== null, 'Speech bubble displayed for petting');

// 3. Test Proactivity Gate
const highUrgencyScore = fsm.evaluateInterruptionScore(0.9);
assert(highUrgencyScore > 0.25, `High urgency scores positively (${highUrgencyScore.toFixed(2)})`);

fsm.inputCadence = 0.95; // User typing fast
const busyScore = fsm.evaluateInterruptionScore(0.3);
assert(busyScore < highUrgencyScore, `Busy user yields lower score (${busyScore.toFixed(2)} vs ${highUrgencyScore.toFixed(2)})`);

// 4. Test Locomotion Bezier Flight
const loco = fsm.locomotion;
loco.pos = { x: 100, y: 800, z: 0 };
loco.startFlightTo(800, 200, 10, 2.0);
assert(loco.isFlying === true, 'Locomotion starts in flying state');
assert(loco.facing === 1, 'Locomotion faces right towards target');

// Step flight 1 second
loco.update(1.0, 'FLYING', false);
assert(loco.pos.x > 100 && loco.pos.x < 800, `Mid-flight position X advanced (${loco.pos.x.toFixed(1)})`);
assert(loco.pos.y < 800, `Mid-flight position Y swooped (${loco.pos.y.toFixed(1)})`);

// Finish flight
loco.update(1.5, 'FLYING', false);
assert(loco.isFlying === false, 'Flight marked completed after duration');
assert(Math.abs(loco.pos.x - 800) < 1, 'Flight arrived at target X');

// 5. Test Gravity Drop & Landing
loco.pos = { x: 400, y: 100, z: 0 };
loco.startGravityDrop(20, -50);
assert(loco.isFalling === true, 'Locomotion enters falling state upon drop');

// Simulate 2.5 seconds of falling
for (let i = 0; i < 50; i++) {
  loco.update(0.05, 'DANGLING', false);
}
assert(loco.isFalling === false, 'Falling terminated upon ground impact');
assert(loco.pos.y === 900 - 75, 'Pet landed softly on taskbar surface');

// 6. Test Circuit Simulation Synergy
fsm.handleCircuitBurnout();
assert(fsm.drives.curiosity > 60, 'Circuit burnout boosted curiosity drive');
assert(fsm.activeSpeech.text.includes('P = V²/R'), 'Speech mentions Ohm/Joule physics law');

fsm.handleCircuitSuccess();
assert(fsm.state === PetState.CELEBRATE, 'Circuit success triggered CELEBRATE state');

// 7. Test Wellness Service
// Mock localStorage if in node environment
if (typeof localStorage === 'undefined') {
  global.localStorage = {
    _data: {},
    getItem(k) { return this._data[k] || null; },
    setItem(k, v) { this._data[k] = v; }
  };
}

const wellness = new BrambleWellnessService();
const initialWater = wellness.getStats().waterCount;
wellness.logWaterIntake();
assert(wellness.getStats().waterCount === initialWater + 1, 'Logged water intake successfully');

wellness.logStretchCompleted();
assert(wellness.getStats().stretchCount === 1, 'Logged eye stretch successfully');

console.log(`\n========================================`);
console.log(`RESULTS: ${passed}/${total} assertions passed!`);
console.log(`========================================`);
