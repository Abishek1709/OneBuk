import * as THREE from 'three';

/**
 * BrambleLocomotion - 6DoF Kinematic Trajectory & Locomotion Engine for Bramble
 * Handles smooth 3D cubic Bezier flight curves, banking physics, gravity drops,
 * taskbar waddling, and screen landmark perching.
 */
export class BrambleLocomotion {
  constructor(bounds = { width: 1200, height: 800 }) {
    this.bounds = bounds;

    // Spatial Position & Orientation
    this.pos = { x: bounds.width * 0.8, y: bounds.height - 75, z: 0 };
    this.targetPos = { ...this.pos };
    this.vel = { x: 0, y: 0, z: 0 };
    this.rot = { x: 0, y: 0, z: 0 }; // Euler angles in radians
    this.facing = 1; // 1 = facing right, -1 = facing left

    // Bezier Flight Curve State
    this.isFlying = false;
    this.flightProgress = 0;
    this.flightDuration = 3.0;
    this.p0 = new THREE.Vector3();
    this.p1 = new THREE.Vector3();
    this.p2 = new THREE.Vector3();
    this.p3 = new THREE.Vector3();

    // Gravity & Drop Physics
    this.isFalling = false;
    this.gravity = 980; // px / s^2

    // Walk State
    this.walkDirection = -1;
    this.walkSpeed = 45; // px / s

    // Orbit State (for laser/cursor chasing)
    this.orbitAngle = 0;
  }

  setBounds(width, height) {
    this.bounds = { width, height };
    this.clampToBounds();
  }

  clampToBounds() {
    const marginX = 50;
    const marginYTop = 50;
    const marginYBottom = 75;

    this.pos.x = THREE.MathUtils.clamp(this.pos.x, marginX, this.bounds.width - marginX);
    this.pos.y = THREE.MathUtils.clamp(this.pos.y, marginYTop, this.bounds.height - marginYBottom);
    this.pos.z = THREE.MathUtils.clamp(this.pos.z, -60, 60);
  }

  /**
   * Plan a smooth 3D cubic Bezier curve from current pos to destination.
   */
  startFlightTo(destX, destY, destZ = 0, duration = 3.2) {
    this.isFlying = true;
    this.isFalling = false;
    this.flightProgress = 0;
    this.flightDuration = Math.max(1.5, duration);

    this.p0.set(this.pos.x, this.pos.y, this.pos.z);
    this.p3.set(destX, destY, destZ);

    // Calculate intelligent swooping control points
    const dx = destX - this.pos.x;
    const dy = destY - this.pos.y;
    const dist = Math.sqrt(dx * dx + dy * dy);

    // Control point 1 lifts upward for takeoff or swoops down
    const liftY = Math.min(this.pos.y - 120, (this.pos.y + destY) * 0.5 - 80);
    this.p1.set(
      this.pos.x + dx * 0.25,
      liftY,
      this.pos.z + (Math.random() - 0.5) * 40
    );

    // Control point 2 aligns with descent
    this.p2.set(
      this.pos.x + dx * 0.75,
      destY - (dy > 0 ? 60 : -40),
      destZ + (Math.random() - 0.5) * 40
    );

    // Update facing direction
    if (Math.abs(dx) > 10) {
      this.facing = dx > 0 ? 1 : -1;
    }
  }

  /**
   * Per-frame locomotion integration
   */
  update(dt, currentState, isDragged = false) {
    if (isDragged) {
      this.isFlying = false;
      this.isFalling = false;
      return;
    }

    if (this.isFalling) {
      this.updateGravityDrop(dt);
      return;
    }

    if (this.isFlying) {
      this.updateFlightBezier(dt);
      return;
    }

    if (currentState === 'WALKING') {
      this.updateWalking(dt);
      return;
    }

    // Default Idle / Perch damping
    this.vel.x *= 0.85;
    this.vel.y *= 0.85;
    this.vel.z *= 0.85;
    this.rot.z = THREE.MathUtils.lerp(this.rot.z, 0, 0.1);
    this.rot.x = THREE.MathUtils.lerp(this.rot.x, 0, 0.1);
  }

  /**
   * Cubic Bezier flight curve interpolation with 3D banking
   */
  updateFlightBezier(dt) {
    this.flightProgress += dt / this.flightDuration;

    if (this.flightProgress >= 1.0) {
      this.flightProgress = 1.0;
      this.isFlying = false;
      this.pos.x = this.p3.x;
      this.pos.y = this.p3.y;
      this.pos.z = this.p3.z;
      this.rot.z = 0;
      this.rot.x = 0;
      return;
    }

    const t = this.flightProgress;
    // Cubic Bezier formula: B(t) = (1-t)^3 P0 + 3(1-t)^2 t P1 + 3(1-t) t^2 P2 + t^3 P3
    const mt = 1 - t;
    const mt2 = mt * mt;
    const mt3 = mt2 * mt;
    const t2 = t * t;
    const t3 = t2 * t;

    const nextX = mt3 * this.p0.x + 3 * mt2 * t * this.p1.x + 3 * mt * t2 * this.p2.x + t3 * this.p3.x;
    const nextY = mt3 * this.p0.y + 3 * mt2 * t * this.p1.y + 3 * mt * t2 * this.p2.y + t3 * this.p3.y;
    const nextZ = mt3 * this.p0.z + 3 * mt2 * t * this.p1.z + 3 * mt * t2 * this.p2.z + t3 * this.p3.z;

    // Calculate tangent vector for banking & pitch
    const vx = (nextX - this.pos.x) / Math.max(dt, 0.001);
    const vy = (nextY - this.pos.y) / Math.max(dt, 0.001);

    this.pos.x = nextX;
    this.pos.y = nextY;
    this.pos.z = nextZ;

    // Banking into turns (rolling body along flight arc)
    const targetBank = THREE.MathUtils.clamp(-vx * 0.0015, -0.45, 0.45);
    this.rot.z = THREE.MathUtils.lerp(this.rot.z, targetBank, 0.15);

    // Pitch along ascent / descent
    const targetPitch = THREE.MathUtils.clamp(vy * 0.0012, -0.35, 0.35);
    this.rot.x = THREE.MathUtils.lerp(this.rot.x, targetPitch, 0.15);

    if (Math.abs(vx) > 15) {
      this.facing = vx > 0 ? 1 : -1;
    }
  }

  /**
   * Taskbar waddle locomotion
   */
  updateWalking(dt) {
    this.pos.x += this.walkDirection * this.walkSpeed * dt;
    this.facing = this.walkDirection > 0 ? 1 : -1;

    // Screen border bounce
    const minX = 70;
    const maxX = this.bounds.width - 70;

    if (this.pos.x <= minX) {
      this.pos.x = minX;
      this.walkDirection = 1;
    } else if (this.pos.x >= maxX) {
      this.pos.x = maxX;
      this.walkDirection = -1;
    }

    // Keep grounded on taskbar
    const groundY = this.bounds.height - 75;
    this.pos.y = THREE.MathUtils.lerp(this.pos.y, groundY, 0.2);
    this.pos.z = THREE.MathUtils.lerp(this.pos.z, 0, 0.1);
    this.rot.z = 0;
    this.rot.x = 0;
  }

  /**
   * Release from drag: tumble and fall under gravity with wing flutter recovery
   */
  startGravityDrop(initialVx = 0, initialVy = 0) {
    this.isFlying = false;
    this.isFalling = true;
    this.vel.x = THREE.MathUtils.clamp(initialVx, -300, 300);
    this.vel.y = Math.min(initialVy, 50); // initial downward velocity
  }

  updateGravityDrop(dt) {
    this.vel.y += this.gravity * dt;
    this.pos.x += this.vel.x * dt;
    this.pos.y += this.vel.y * dt;

    const groundY = this.bounds.height - 75;

    // Wing flutter air resistance slows terminal velocity
    if (this.vel.y > 650) {
      this.vel.y = 650;
    }

    // Soft landing on taskbar
    if (this.pos.y >= groundY) {
      this.pos.y = groundY;
      this.vel.y = 0;
      this.vel.x = 0;
      this.isFalling = false;
      this.rot.z = 0;
      this.rot.x = 0;
    }

    this.clampToBounds();
  }

  /**
   * Pick random attractive landmark in the operating viewport
   */
  pickRandomPerchLandmark() {
    const width = this.bounds.width;
    const height = this.bounds.height;

    const spots = [
      // Top Navigation bar perch
      { x: width * 0.35, y: 65, z: -10, name: 'Navbar Center' },
      { x: width * 0.72, y: 65, z: -10, name: 'Navbar Right' },
      // Floating side perches
      { x: 90, y: height * 0.45, z: 10, name: 'Left Margin' },
      { x: width - 90, y: height * 0.4, z: 10, name: 'Right Margin' },
      // Mid-screen window header perch
      { x: width * 0.5, y: height * 0.28, z: 0, name: 'Card Header' },
      // Taskbar home perch
      { x: width * 0.82, y: height - 75, z: 0, name: 'Taskbar Home' },
      { x: width * 0.2, y: height - 75, z: 0, name: 'Taskbar Left' }
    ];

    return spots[Math.floor(Math.random() * spots.length)];
  }
}
