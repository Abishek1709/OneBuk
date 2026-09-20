import * as THREE from 'three';

/**
 * BrambleModel - Articulated 3D Character Rig for Bramble the Pygmy Drake
 * Perfected Chibi Proportions:
 * - Slimmer, streamlined body so the dragon is not an oversized round blob
 * - Large, majestic articulated wings with prominent wingspan
 * - Prominent expressive head with front-facing anime eyes, snout, and animated jaw
 * - 4 Articulated limbs with cute paws and claws
 * - 5-segment spring tail with buttercup spade tip
 */
export class BrambleModel {
  constructor() {
    this.root = new THREE.Group();
    this.root.scale.set(0.28, 0.28, 0.28);

    // Color Palette
    this.colors = {
      mossLight: '#4caf50',
      mossDark: '#2e7d32',
      bellyYellow: '#fef08a',
      bellyAmber: '#f59e0b',
      hornAmber: 0xf59e0b,
      wingBone: 0x1b5e20,
      sproutGreen: 0x4ade80,
      eyeWhite: 0xffffff,
      eyePupil: 0x0f172a,
      eyeIris: 0x10b981
    };

    // Procedural High-Res Textures
    this.skinTexture = this.createSkinTexture();
    this.bellyTexture = this.createBellyTexture();
    this.wingTexture = this.createWingTexture();
    this.eyeTexture = this.createEyeTexture();

    // Standard PBR Materials
    this.matBody = new THREE.MeshStandardMaterial({
      color: 0x4caf50,
      map: this.skinTexture,
      roughness: 0.52,
      metalness: 0.04
    });

    this.matBelly = new THREE.MeshStandardMaterial({
      color: 0xfff9c4,
      map: this.bellyTexture,
      emissive: 0xf59e0b,
      emissiveMap: this.bellyTexture,
      emissiveIntensity: 0.42,
      roughness: 0.4
    });

    this.matHorns = new THREE.MeshStandardMaterial({
      color: this.colors.hornAmber,
      roughness: 0.28,
      metalness: 0.12
    });

    this.matWingBone = new THREE.MeshStandardMaterial({
      color: this.colors.wingBone,
      roughness: 0.5
    });

    this.matWingMembrane = new THREE.MeshStandardMaterial({
      color: 0x86efac,
      map: this.wingTexture,
      transparent: true,
      opacity: 0.92,
      roughness: 0.42,
      side: THREE.DoubleSide
    });

    this.matSprout = new THREE.MeshStandardMaterial({
      color: this.colors.sproutGreen,
      roughness: 0.35,
      side: THREE.DoubleSide
    });

    this.matEye = new THREE.MeshStandardMaterial({
      map: this.eyeTexture,
      roughness: 0.1,
      metalness: 0.05
    });

    // Rig Nodes
    this.bodyGroup = null;
    this.torsoMesh = null;
    this.belly = null;
    this.bellyLight = null;

    this.head = null;
    this.snout = null;
    this.jaw = null;
    this.leftEye = null;
    this.rightEye = null;
    this.leftLid = null;
    this.rightLid = null;

    this.leftWing = null;
    this.rightWing = null;
    this.leftWingElbow = null;
    this.rightWingElbow = null;

    this.leftArm = null;
    this.rightArm = null;
    this.leftLeg = null;
    this.rightLeg = null;

    this.tailSegments = [];
    this.waterBottleProp = null;
    this.marshmallowProp = null;

    // Dynamic Topic Costume & Prop Groups
    this.currentTheme = null;
    this.topicPropsHead = null;
    this.topicPropsBody = null;
    this.topicPropsArm = null;
    this.fluxRingMesh = null;

    // Kinematics Timers
    this.animTime = 0;
    this.blinkTimer = 0;
    this.blinkProgress = 0;
    this.celebrateFlip = 0;

    this.buildArticulatedRig();
    this.buildProps();
  }

  // --- PROCEDURAL TEXTURES ---

  createSkinTexture() {
    const canvas = document.createElement('canvas');
    canvas.width = 512;
    canvas.height = 512;
    const ctx = canvas.getContext('2d');

    const grad = ctx.createLinearGradient(0, 0, 0, 512);
    grad.addColorStop(0, '#52b756');
    grad.addColorStop(1, '#2e7d32');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 512, 512);

    ctx.fillStyle = 'rgba(255, 255, 255, 0.08)';
    for (let i = 0; i < 300; i++) {
      ctx.beginPath();
      ctx.arc(Math.random() * 512, Math.random() * 512, 1 + Math.random() * 2, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.fillStyle = 'rgba(20, 83, 45, 0.15)';
    for (let i = 0; i < 300; i++) {
      ctx.beginPath();
      ctx.arc(Math.random() * 512, Math.random() * 512, 1 + Math.random() * 2.5, 0, Math.PI * 2);
      ctx.fill();
    }

    const tex = new THREE.CanvasTexture(canvas);
    tex.wrapS = THREE.RepeatWrapping;
    tex.wrapT = THREE.RepeatWrapping;
    return tex;
  }

  createBellyTexture() {
    const canvas = document.createElement('canvas');
    canvas.width = 512;
    canvas.height = 512;
    const ctx = canvas.getContext('2d');

    ctx.fillStyle = '#fef08a';
    ctx.fillRect(0, 0, 512, 512);

    const glow = ctx.createRadialGradient(256, 256, 30, 256, 256, 230);
    glow.addColorStop(0, 'rgba(245, 158, 11, 0.95)');
    glow.addColorStop(0.5, 'rgba(251, 191, 36, 0.6)');
    glow.addColorStop(1, 'rgba(254, 240, 138, 0)');
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, 512, 512);

    ctx.strokeStyle = 'rgba(217, 119, 6, 0.4)';
    ctx.lineWidth = 6;
    ctx.lineCap = 'round';
    for (let y = 110; y <= 410; y += 65) {
      ctx.beginPath();
      ctx.moveTo(120, y);
      ctx.quadraticCurveTo(256, y + 25, 392, y);
      ctx.stroke();
    }

    return new THREE.CanvasTexture(canvas);
  }

  createWingTexture() {
    const canvas = document.createElement('canvas');
    canvas.width = 512;
    canvas.height = 512;
    const ctx = canvas.getContext('2d');

    const grad = ctx.createLinearGradient(0, 0, 512, 512);
    grad.addColorStop(0, 'rgba(134, 239, 172, 0.95)');
    grad.addColorStop(1, 'rgba(74, 222, 128, 0.85)');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 512, 512);

    ctx.strokeStyle = 'rgba(21, 128, 61, 0.45)';
    ctx.lineWidth = 4;
    for (let i = 0; i < 5; i++) {
      ctx.beginPath();
      ctx.moveTo(30, 30);
      ctx.quadraticCurveTo(180 + i * 55, 140 + i * 45, 480, 70 + i * 90);
      ctx.stroke();
    }

    return new THREE.CanvasTexture(canvas);
  }

  createEyeTexture() {
    const canvas = document.createElement('canvas');
    canvas.width = 256;
    canvas.height = 256;
    const ctx = canvas.getContext('2d');

    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, 256, 256);

    ctx.fillStyle = '#0f172a';
    ctx.beginPath();
    ctx.arc(128, 128, 88, 0, Math.PI * 2);
    ctx.fill();

    const iris = ctx.createRadialGradient(128, 175, 10, 128, 175, 60);
    iris.addColorStop(0, 'rgba(16, 185, 129, 0.85)');
    iris.addColorStop(1, 'rgba(16, 185, 129, 0)');
    ctx.fillStyle = iris;
    ctx.beginPath();
    ctx.arc(128, 160, 65, 0, Math.PI * 2);
    ctx.fill();

    ctx.fillStyle = '#ffffff';
    ctx.beginPath();
    ctx.arc(162, 94, 26, 0, Math.PI * 2);
    ctx.fill();

    ctx.beginPath();
    ctx.arc(98, 162, 14, 0, Math.PI * 2);
    ctx.fill();

    return new THREE.CanvasTexture(canvas);
  }

  // --- RIG CONSTRUCTION WITH BALANCED PROPORTIONS ---

  buildArticulatedRig() {
    // 1. Torso Group (Streamlined, elegant baby dragon torso)
    this.bodyGroup = new THREE.Group();
    this.bodyGroup.position.set(0, 0, 0);

    // Slimmer, tapered torso (radius reduced from 1.25 to 0.88)
    const torsoGeo = new THREE.SphereGeometry(0.88, 32, 28);
    torsoGeo.scale(0.92, 1.15, 0.95);
    this.torsoMesh = new THREE.Mesh(torsoGeo, this.matBody);
    this.torsoMesh.castShadow = true;
    this.bodyGroup.add(this.torsoMesh);

    // Snug, natural underbelly plate
    const bellyGeo = new THREE.SphereGeometry(0.74, 32, 24);
    bellyGeo.scale(0.85, 1.08, 0.88);
    this.belly = new THREE.Mesh(bellyGeo, this.matBelly);
    this.belly.position.set(0, -0.06, 0.38);
    this.bodyGroup.add(this.belly);

    // Chest Bioluminescent Point Light
    this.bellyLight = new THREE.PointLight(0xf59e0b, 1.3, 5.0);
    this.bellyLight.position.set(0, 0.1, 0.75);
    this.bodyGroup.add(this.bellyLight);

    // Dorsal Spines (Soft Amber Cones)
    for (let i = 0; i < 4; i++) {
      const spineGeo = new THREE.ConeGeometry(0.12, 0.35 - i * 0.05, 16);
      const spine = new THREE.Mesh(spineGeo, this.matHorns);
      spine.position.set(0, 0.65 - i * 0.32, -0.72 + i * 0.12);
      spine.rotation.x = -Math.PI / 4 + i * 0.12;
      this.bodyGroup.add(spine);
    }

    this.root.add(this.bodyGroup);

    // 2. Head Group (Prominent, cute, chibi-proportioned head)
    this.head = new THREE.Group();
    this.head.position.set(0, 0.98, 0.52);

    // Rounded skull with chubby cheeks
    const skullGeo = new THREE.SphereGeometry(1.02, 32, 28);
    skullGeo.scale(1.12, 0.98, 1.08);
    const skull = new THREE.Mesh(skullGeo, this.matBody);
    skull.castShadow = true;
    this.head.add(skull);

    // Cute Snout Muzzle
    const snoutGeo = new THREE.CylinderGeometry(0.42, 0.58, 0.54, 20);
    snoutGeo.rotateX(Math.PI / 2);
    snoutGeo.scale(1.05, 0.72, 1.0);
    this.snout = new THREE.Mesh(snoutGeo, this.matBody);
    this.snout.position.set(0, -0.2, 0.82);
    this.head.add(this.snout);

    // Nostrils
    for (let s of [-1, 1]) {
      const nosGeo = new THREE.SphereGeometry(0.055, 8, 8);
      const nosMat = new THREE.MeshBasicMaterial({ color: 0x1b5e20 });
      const nos = new THREE.Mesh(nosGeo, nosMat);
      nos.position.set(s * 0.16, -0.15, 1.15);
      this.head.add(nos);
    }

    // Rosy Cheeks
    for (let s of [-1, 1]) {
      const blushGeo = new THREE.CircleGeometry(0.22, 16);
      const blushMat = new THREE.MeshBasicMaterial({
        color: 0xfb7185,
        transparent: true,
        opacity: 0.65,
        side: THREE.DoubleSide
      });
      const blush = new THREE.Mesh(blushGeo, blushMat);
      blush.position.set(s * 0.74, -0.15, 0.62);
      blush.rotation.y = s * Math.PI / 4;
      this.head.add(blush);
    }

    // Articulated Lower Jaw (Opens for yawning, drinking, smiling)
    this.jaw = new THREE.Group();
    this.jaw.position.set(0, -0.28, 0.55);
    const jawGeo = new THREE.SphereGeometry(0.4, 16, 14);
    jawGeo.scale(0.95, 0.36, 1.0);
    const jawMesh = new THREE.Mesh(jawGeo, this.matBody);
    jawMesh.position.set(0, -0.08, 0.2);
    this.jaw.add(jawMesh);
    this.head.add(this.jaw);

    // Buttercup Horns
    for (let s of [-1, 1]) {
      const hornGeo = new THREE.ConeGeometry(0.2, 0.75, 20);
      hornGeo.translate(0, 0.38, 0);
      const horn = new THREE.Mesh(hornGeo, this.matHorns);
      horn.position.set(s * 0.5, 0.8, -0.1);
      horn.rotation.set(-0.35, 0, s * 0.42);
      this.head.add(horn);
    }

    // Moss Sprout Crest
    const sproutStemGeo = new THREE.CylinderGeometry(0.03, 0.04, 0.36, 8);
    sproutStemGeo.translate(0, 0.18, 0);
    const sproutStem = new THREE.Mesh(sproutStemGeo, this.matSprout);
    sproutStem.position.set(0, 0.94, 0.08);

    for (let s of [-1, 1]) {
      const leafGeo = new THREE.SphereGeometry(0.15, 12, 8);
      leafGeo.scale(1.3, 0.25, 0.75);
      const leaf = new THREE.Mesh(leafGeo, this.matSprout);
      leaf.position.set(s * 0.11, 0.32, 0);
      leaf.rotation.set(0.2, 0, s * 0.65);
      sproutStem.add(leaf);
    }
    this.head.add(sproutStem);

    // Front-Facing Anime Eyes & Animated Eyelids
    const eyeGeo = new THREE.SphereGeometry(0.35, 24, 20);
    eyeGeo.rotateY(Math.PI);

    // Left Eye
    this.leftEye = new THREE.Group();
    this.leftEye.position.set(-0.44, 0.12, 0.78);
    const lMesh = new THREE.Mesh(eyeGeo, this.matEye);
    this.leftEye.add(lMesh);

    const lidGeo = new THREE.SphereGeometry(0.37, 20, 14, 0, Math.PI * 2, 0, Math.PI / 2);
    this.leftLid = new THREE.Mesh(lidGeo, this.matBody);
    this.leftLid.rotation.x = -Math.PI / 2; // Open
    this.leftEye.add(this.leftLid);
    this.head.add(this.leftEye);

    // Right Eye
    this.rightEye = new THREE.Group();
    this.rightEye.position.set(0.44, 0.12, 0.78);
    const rMesh = new THREE.Mesh(eyeGeo, this.matEye);
    this.rightEye.add(rMesh);

    this.rightLid = new THREE.Mesh(lidGeo, this.matBody);
    this.rightLid.rotation.x = -Math.PI / 2; // Open
    this.rightEye.add(this.rightLid);
    this.head.add(this.rightEye);

    this.bodyGroup.add(this.head);

    // 3. Large, Majestic Articulated Wings (Prominent wingspan)
    this.leftWing = this.createDualJointWing(false);
    this.leftWing.position.set(-0.68, 0.62, -0.15);
    this.rightWing = this.createDualJointWing(true);
    this.rightWing.position.set(0.68, 0.62, -0.15);
    this.bodyGroup.add(this.leftWing, this.rightWing);

    // 4. Front Arms & Paws
    this.leftArm = this.createArm(-0.52, 0.12, 0.48, false);
    this.rightArm = this.createArm(0.52, 0.12, 0.48, true);
    this.bodyGroup.add(this.leftArm, this.rightArm);

    // 5. Hind Legs & Feet
    this.leftLeg = this.createLeg(-0.62, -0.65, 0.12);
    this.rightLeg = this.createLeg(0.62, -0.65, 0.12);
    this.bodyGroup.add(this.leftLeg, this.rightLeg);

    // 6. 5-Segment Spring Tail
    this.buildArticulatedTail();

    // 7. Props: Glass Water Canteen & Marshmallow
    this.buildProps();
  }

  createDualJointWing(isRight = false) {
    const shoulderGroup = new THREE.Group();
    const sign = isRight ? 1 : -1;

    // Longer, strong shoulder arm bone (length 1.15)
    const armGeo = new THREE.CylinderGeometry(0.11, 0.08, 1.15, 12);
    armGeo.translate(0, 0.58, 0);
    const arm = new THREE.Mesh(armGeo, this.matWingBone);
    arm.rotation.z = sign * Math.PI / 3;
    shoulderGroup.add(arm);

    // Elbow Joint Group
    const elbowGroup = new THREE.Group();
    elbowGroup.position.set(sign * 0.98, 0.58, 0);

    // Finger Ribs (length 1.35)
    for (let f = 0; f < 3; f++) {
      const fingerGeo = new THREE.CylinderGeometry(0.055, 0.025, 1.35 - f * 0.2, 8);
      fingerGeo.translate(0, 0.65, 0);
      const finger = new THREE.Mesh(fingerGeo, this.matWingBone);
      finger.rotation.z = sign * (-Math.PI / 4 + f * 0.28);
      elbowGroup.add(finger);
    }

    // Wide, prominent wing membrane (span increased to 2.5)
    const shape = new THREE.Shape();
    shape.moveTo(0, 0);
    shape.quadraticCurveTo(sign * 1.0, 1.6, sign * 2.5, 1.35);
    shape.quadraticCurveTo(sign * 2.0, 0.45, sign * 1.65, -0.35);
    shape.quadraticCurveTo(sign * 0.85, -0.1, 0, 0);

    const memGeo = new THREE.ShapeGeometry(shape);
    const membrane = new THREE.Mesh(memGeo, this.matWingMembrane);
    membrane.position.set(0, 0.05, 0);
    elbowGroup.add(membrane);

    shoulderGroup.add(elbowGroup);

    if (isRight) {
      this.rightWingElbow = elbowGroup;
    } else {
      this.leftWingElbow = elbowGroup;
    }

    return shoulderGroup;
  }

  createArm(x, y, z, isRight = false) {
    const arm = new THREE.Group();
    arm.position.set(x, y, z);

    const armGeo = new THREE.CylinderGeometry(0.14, 0.18, 0.52, 14);
    const armMesh = new THREE.Mesh(armGeo, this.matBody);
    armMesh.castShadow = true;
    arm.add(armMesh);

    const pawGeo = new THREE.SphereGeometry(0.17, 12, 10);
    const paw = new THREE.Mesh(pawGeo, this.matBody);
    paw.position.set(0, -0.28, 0.07);
    arm.add(paw);

    for (let i = -1; i <= 1; i++) {
      const clawGeo = new THREE.ConeGeometry(0.04, 0.12, 8);
      clawGeo.rotateX(Math.PI / 2);
      const claw = new THREE.Mesh(clawGeo, this.matHorns);
      claw.position.set(i * 0.08, -0.31, 0.19);
      arm.add(claw);
    }

    return arm;
  }

  createLeg(x, y, z) {
    const leg = new THREE.Group();
    leg.position.set(x, y, z);

    const thighGeo = new THREE.SphereGeometry(0.4, 16, 14);
    thighGeo.scale(0.8, 1.05, 1.05);
    const thigh = new THREE.Mesh(thighGeo, this.matBody);
    thigh.castShadow = true;
    leg.add(thigh);

    const footGeo = new THREE.SphereGeometry(0.24, 14, 10);
    footGeo.scale(0.95, 0.45, 1.2);
    const foot = new THREE.Mesh(footGeo, this.matBody);
    foot.position.set(0, -0.36, 0.18);
    leg.add(foot);

    for (let i = -1; i <= 1; i++) {
      const toeGeo = new THREE.SphereGeometry(0.08, 8, 8);
      const toe = new THREE.Mesh(toeGeo, this.matBody);
      toe.position.set(i * 0.1, -0.38, 0.4);
      leg.add(toe);
    }

    return leg;
  }

  buildArticulatedTail() {
    this.tailSegments = [];
    let parent = this.bodyGroup;
    let zOffset = -0.85;

    for (let i = 0; i < 5; i++) {
      const joint = new THREE.Group();
      joint.position.set(0, -0.12 - i * 0.03, zOffset);
      const radius = 0.34 - i * 0.055;
      const segGeo = new THREE.CylinderGeometry(radius * 0.78, radius, 0.46, 14);
      segGeo.rotateX(-Math.PI / 3);
      const seg = new THREE.Mesh(segGeo, this.matBody);
      joint.add(seg);

      if (i === 4) {
        const spadeGeo = new THREE.ConeGeometry(0.34, 0.65, 4);
        spadeGeo.rotateX(Math.PI / 2);
        spadeGeo.rotateZ(Math.PI);
        const spade = new THREE.Mesh(spadeGeo, this.matHorns);
        spade.position.set(0, 0.12, -0.46);
        joint.add(spade);
      }

      parent.add(joint);
      this.tailSegments.push(joint);
      parent = joint;
      zOffset = -0.38;
    }
  }

  buildProps() {
    this.waterBottleProp = new THREE.Group();
    const bottleGeo = new THREE.CylinderGeometry(0.18, 0.18, 0.62, 16);
    const bottleMat = new THREE.MeshStandardMaterial({
      color: 0x38bdf8,
      transparent: true,
      opacity: 0.82,
      roughness: 0.15
    });
    const bottle = new THREE.Mesh(bottleGeo, bottleMat);
    this.waterBottleProp.add(bottle);

    const capGeo = new THREE.CylinderGeometry(0.1, 0.1, 0.1, 12);
    const capMat = new THREE.MeshStandardMaterial({ color: 0xffffff });
    const cap = new THREE.Mesh(capGeo, capMat);
    cap.position.set(0, 0.34, 0);
    this.waterBottleProp.add(cap);

    const strawGeo = new THREE.CylinderGeometry(0.035, 0.035, 0.52, 8);
    const strawMat = new THREE.MeshBasicMaterial({ color: 0xfacc15 });
    const straw = new THREE.Mesh(strawGeo, strawMat);
    straw.position.set(0.035, 0.42, 0);
    straw.rotation.z = -0.3;
    this.waterBottleProp.add(straw);

    this.waterBottleProp.position.set(0, 0.08, 1.1);
    this.waterBottleProp.visible = false;
    this.bodyGroup.add(this.waterBottleProp);

    this.marshmallowProp = new THREE.Group();
    const stickGeo = new THREE.CylinderGeometry(0.025, 0.025, 1.2, 6);
    const stickMat = new THREE.MeshStandardMaterial({ color: 0x8d6e63 });
    const stick = new THREE.Mesh(stickGeo, stickMat);
    stick.rotation.x = Math.PI / 2;
    this.marshmallowProp.add(stick);

    const mallowGeo = new THREE.CylinderGeometry(0.16, 0.16, 0.3, 14);
    const mallowMat = new THREE.MeshStandardMaterial({
      color: 0xfff9c4,
      roughness: 0.72
    });
    const mallow = new THREE.Mesh(mallowGeo, mallowMat);
    mallow.position.set(0, 0, 0.6);
    this.marshmallowProp.add(mallow);

    this.marshmallowProp.position.set(0.48, 0.18, 0.75);
    this.marshmallowProp.visible = false;
    this.bodyGroup.add(this.marshmallowProp);
  }

  /**
   * Transforms Bramble's costume and hand-held props based on the primed domain/topic.
   * Topics supported: Optics, Chemistry, Magnetism, Electric Circuits.
   */
  setTopicTheme(topicName = '') {
    if (!this.head || !this.bodyGroup) return;

    // Clean up previous topic accessories
    if (this.topicPropsHead) {
      this.head.remove(this.topicPropsHead);
      this.topicPropsHead = null;
    }
    if (this.topicPropsBody) {
      this.bodyGroup.remove(this.topicPropsBody);
      this.topicPropsBody = null;
    }
    if (this.topicPropsArm) {
      this.rightArm.remove(this.topicPropsArm);
      this.topicPropsArm = null;
    }
    this.fluxRingMesh = null;

    const t = (topicName || '').toLowerCase();
    this.currentTheme = t;

    this.topicPropsHead = new THREE.Group();
    this.head.add(this.topicPropsHead);

    this.topicPropsBody = new THREE.Group();
    this.bodyGroup.add(this.topicPropsBody);

    this.topicPropsArm = new THREE.Group();
    this.rightArm.add(this.topicPropsArm);

    if (t.includes('optic')) {
      // 1. OPTICS THEME: Prism Spectacles + Rainbow Dispersion Beam + Laser Wand
      const frameMat = new THREE.MeshStandardMaterial({
        color: 0x38bdf8,
        metalness: 0.8,
        roughness: 0.2
      });
      const glassMat = new THREE.MeshStandardMaterial({
        color: 0xa5f3fc,
        transparent: true,
        opacity: 0.65,
        roughness: 0.1
      });

      for (let s of [-1, 1]) {
        // Lens rim
        const rimGeo = new THREE.TorusGeometry(0.38, 0.04, 12, 24);
        const rim = new THREE.Mesh(rimGeo, frameMat);
        rim.position.set(s * 0.44, 0.12, 1.05);
        this.topicPropsHead.add(rim);

        // Glass lens
        const lensGeo = new THREE.CylinderGeometry(0.36, 0.36, 0.02, 24);
        lensGeo.rotateX(Math.PI / 2);
        const lens = new THREE.Mesh(lensGeo, glassMat);
        lens.position.set(s * 0.44, 0.12, 1.05);
        this.topicPropsHead.add(lens);
      }

      // Bridge between spectacles
      const bridgeGeo = new THREE.CylinderGeometry(0.03, 0.03, 0.35, 8);
      bridgeGeo.rotateZ(Math.PI / 2);
      const bridge = new THREE.Mesh(bridgeGeo, frameMat);
      bridge.position.set(0, 0.16, 1.07);
      this.topicPropsHead.add(bridge);

      // Rainbow prism crystal over crest
      const prismGeo = new THREE.ConeGeometry(0.22, 0.45, 3);
      const prismMat = new THREE.MeshStandardMaterial({
        color: 0xffffff,
        emissive: 0x38bdf8,
        emissiveIntensity: 0.6,
        roughness: 0.1
      });
      const prism = new THREE.Mesh(prismGeo, prismMat);
      prism.position.set(0, 1.25, 0.15);
      this.topicPropsHead.add(prism);

      // Laser Ray Wand in right arm
      const wandGeo = new THREE.CylinderGeometry(0.03, 0.04, 0.8, 12);
      const wandMat = new THREE.MeshStandardMaterial({ color: 0x3b82f6, metalness: 0.9, roughness: 0.2 });
      const wand = new THREE.Mesh(wandGeo, wandMat);
      wand.rotation.x = Math.PI / 2;
      wand.position.set(0.1, -0.15, 0.45);
      this.topicPropsArm.add(wand);

      // Laser tip emitter
      const tipGeo = new THREE.SphereGeometry(0.08, 12, 12);
      const tipMat = new THREE.MeshBasicMaterial({ color: 0xef4444 });
      const tip = new THREE.Mesh(tipGeo, tipMat);
      tip.position.set(0.1, -0.15, 0.9);
      this.topicPropsArm.add(tip);

    } else if (t.includes('chem') || t.includes('reaction')) {
      // 2. CHEMISTRY THEME: Amber Laboratory Safety Visor + Bubbling Erlenmeyer Flask
      const visorGeo = new THREE.CylinderGeometry(0.72, 0.72, 0.28, 24, 1, true, -Math.PI / 2.5, Math.PI * 0.8);
      const visorMat = new THREE.MeshStandardMaterial({
        color: 0xf59e0b,
        transparent: true,
        opacity: 0.75,
        roughness: 0.15,
        side: THREE.DoubleSide
      });
      const visor = new THREE.Mesh(visorGeo, visorMat);
      visor.position.set(0, 0.12, 0.48);
      visor.rotation.y = Math.PI;
      this.topicPropsHead.add(visor);

      // Erlenmeyer Flask in right hand
      const flaskBodyGeo = new THREE.ConeGeometry(0.28, 0.48, 16);
      const flaskMat = new THREE.MeshStandardMaterial({
        color: 0x10b981,
        transparent: true,
        opacity: 0.85,
        roughness: 0.2
      });
      const flask = new THREE.Mesh(flaskBodyGeo, flaskMat);
      flask.position.set(0.15, -0.1, 0.55);
      this.topicPropsArm.add(flask);

      // Flask neck
      const neckGeo = new THREE.CylinderGeometry(0.07, 0.07, 0.22, 12);
      const neckMat = new THREE.MeshStandardMaterial({ color: 0xffffff, transparent: true, opacity: 0.6 });
      const neck = new THREE.Mesh(neckGeo, neckMat);
      neck.position.set(0.15, 0.16, 0.55);
      this.topicPropsArm.add(neck);

      // Bubbling catalyst particles
      for (let i = 0; i < 4; i++) {
        const bubbleGeo = new THREE.SphereGeometry(0.04, 8, 8);
        const bubbleMat = new THREE.MeshBasicMaterial({ color: 0x34d399 });
        const bubble = new THREE.Mesh(bubbleGeo, bubbleMat);
        bubble.position.set(0.15 + (Math.sin(i * 1.5) * 0.08), 0.25 + i * 0.08, 0.55);
        this.topicPropsArm.add(bubble);
      }

    } else if (t.includes('magnet')) {
      // 3. MAGNETISM THEME: Floating Magnetic Flux Torus + Horseshoe Magnet
      const fluxTorusGeo = new THREE.TorusGeometry(0.75, 0.035, 12, 36);
      const fluxMat = new THREE.MeshStandardMaterial({
        color: 0xf59e0b,
        emissive: 0xf59e0b,
        emissiveIntensity: 0.7,
        roughness: 0.3
      });
      this.fluxRingMesh = new THREE.Mesh(fluxTorusGeo, fluxMat);
      this.fluxRingMesh.rotation.x = Math.PI / 2.3;
      this.fluxRingMesh.position.set(0, 1.25, 0);
      this.topicPropsHead.add(this.fluxRingMesh);

      // Horseshoe magnet held in right hand
      const horseshoeGeo = new THREE.TorusGeometry(0.24, 0.06, 12, 24, Math.PI);
      const northMat = new THREE.MeshStandardMaterial({ color: 0xef4444 }); // Red North pole
      const horseshoe = new THREE.Mesh(horseshoeGeo, northMat);
      horseshoe.rotation.z = Math.PI / 2;
      horseshoe.position.set(0.12, -0.1, 0.5);
      this.topicPropsArm.add(horseshoe);

      // Blue South pole tip
      const southGeo = new THREE.BoxGeometry(0.12, 0.12, 0.12);
      const southMat = new THREE.MeshStandardMaterial({ color: 0x3b82f6 }); // Blue South pole
      const southTip = new THREE.Mesh(southGeo, southMat);
      southTip.position.set(0.12, -0.32, 0.5);
      this.topicPropsArm.add(southTip);

    } else {
      // 4. CIRCUITS / ELECTRICITY THEME (Default): Lightning Crest + Battery Pack
      const boltGroup = new THREE.Group();
      const boltMat = new THREE.MeshStandardMaterial({
        color: 0x38bdf8,
        emissive: 0x38bdf8,
        emissiveIntensity: 0.8,
        roughness: 0.2
      });
      const b1 = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.05, 0.35, 8), boltMat);
      b1.rotation.z = 0.5;
      b1.position.set(-0.06, 1.2, 0.1);
      const b2 = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.05, 0.35, 8), boltMat);
      b2.rotation.z = -0.6;
      b2.position.set(0.06, 1.4, 0.1);
      boltGroup.add(b1, b2);
      this.topicPropsHead.add(boltGroup);

      // Battery Cell Backpack on torso
      const batGeo = new THREE.CylinderGeometry(0.2, 0.2, 0.65, 16);
      const batMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, metalness: 0.7, roughness: 0.3 });
      const battery = new THREE.Mesh(batGeo, batMat);
      battery.position.set(0, 0.3, -0.65);
      battery.rotation.z = Math.PI / 2;
      this.topicPropsBody.add(battery);

      // Golden positive terminal
      const termGeo = new THREE.CylinderGeometry(0.08, 0.08, 0.15, 12);
      const termMat = new THREE.MeshStandardMaterial({ color: 0xf59e0b, metalness: 0.9, roughness: 0.1 });
      const terminal = new THREE.Mesh(termGeo, termMat);
      terminal.position.set(0.38, 0.3, -0.65);
      terminal.rotation.z = Math.PI / 2;
      this.topicPropsBody.add(terminal);
    }
  }

  /**
   * Main per-frame animation step called by Three.js render loop.
   */
  update(dt, state = 'IDLE', mood = 'HAPPY', mouseScreen = { x: 0, y: 0 }, isDragged = false) {
    this.animTime += dt;

    // 1. Respiration Breathing Wave & Belly Glow
    const breath = Math.sin(this.animTime * 2.8);
    this.torsoMesh.scale.set(0.92 + breath * 0.02, 1.15 + breath * 0.03, 0.95 + breath * 0.015);
    this.matBelly.emissiveIntensity = 0.42 + breath * 0.2;
    if (this.bellyLight) {
      this.bellyLight.intensity = 1.3 + breath * 0.5;
    }

    // Animate topic theme accessories (e.g. magnetic flux ring orbit)
    if (this.fluxRingMesh) {
      this.fluxRingMesh.rotation.z += dt * 2.2;
    }

    // 2. Autonomous Eyelid Blinking
    this.blinkTimer += dt;
    if (this.blinkTimer > 3.8) {
      this.blinkProgress = Math.sin((this.blinkTimer - 3.8) * Math.PI / 0.18);
      if (this.blinkTimer > 3.98) {
        this.blinkTimer = Math.random() * 1.8;
        this.blinkProgress = 0;
      }
    }
    const lidRot = -Math.PI / 2 + this.blinkProgress * (Math.PI / 2);
    if (this.leftLid) this.leftLid.rotation.x = lidRot;
    if (this.rightLid) this.rightLid.rotation.x = lidRot;

    // 3. Head & Gaze Follows Cursor
    if (!isDragged && state !== 'NAP') {
      const targetHeadYaw = THREE.MathUtils.clamp(-mouseScreen.x * 0.6, -0.55, 0.55);
      const targetHeadPitch = THREE.MathUtils.clamp(mouseScreen.y * 0.4, -0.32, 0.4);
      this.head.rotation.y = THREE.MathUtils.lerp(this.head.rotation.y, targetHeadYaw, 0.1);
      this.head.rotation.x = THREE.MathUtils.lerp(this.head.rotation.x, targetHeadPitch, 0.1);
    }

    // 4. Props Visibility
    this.waterBottleProp.visible = (state === 'DRINK_WATER' || state === 'HYDRATE_RITUAL');
    this.marshmallowProp.visible = (state === 'MARSHMALLOW_BREAK' || state === 'CELEBRATE');

    // 5. State-Specific Articulated Kinematics
    switch (state) {
      case 'FLYING':
      case 'CHASE_CURSOR':
        this.animateFlying(dt);
        break;
      case 'PERCH_WINDOW':
      case 'PERCH_TOP':
      case 'PERCH':
        this.animatePerching(dt);
        break;
      case 'WALKING':
        this.animateWalking(dt);
        break;
      case 'DRINK_WATER':
        this.animateDrinking(dt);
        break;
      case 'STRETCH':
        this.animateStretching(dt);
        break;
      case 'HEAT_PANIC':
        this.animateHeatPanic(dt);
        break;
      case 'NAP':
        this.animateNapping(dt);
        break;
      case 'DANGLING':
        this.animateDangling(dt);
        break;
      case 'CELEBRATE':
        this.animateCelebration(dt);
        break;
      case 'IDLE':
      default:
        this.animateIdle(dt);
        break;
    }

    // 6. 5-Segment Spring Tail with Inertia
    this.tailSegments.forEach((joint, idx) => {
      const lag = (idx + 1) * 0.18;
      const sway = Math.sin(this.animTime * 3.5 - lag) * (0.24 + idx * 0.08);
      joint.rotation.y = THREE.MathUtils.lerp(joint.rotation.y, sway, 0.15);
      joint.rotation.x = Math.sin(this.animTime * 2.0) * 0.05;
    });
  }

  animateIdle(dt) {
    this.leftWing.rotation.set(0.2, 0.1, -0.6);
    this.rightWing.rotation.set(0.2, -0.1, 0.6);
    this.leftWingElbow.rotation.set(0, 0, 0.3);
    this.rightWingElbow.rotation.set(0, 0, -0.3);

    this.leftArm.rotation.set(0, 0, 0);
    this.rightArm.rotation.set(0, 0, 0);
    this.leftLeg.rotation.set(0, 0, 0);
    this.rightLeg.rotation.set(0, 0, 0);

    this.bodyGroup.position.y = Math.sin(this.animTime * 2.8) * 0.05;
    this.bodyGroup.rotation.set(0, 0, 0);
    this.jaw.rotation.x = 0;
  }

  animateFlying(dt) {
    const flapShoulder = Math.sin(this.animTime * 14.0) * 0.85;
    const flapElbow = Math.sin(this.animTime * 14.0 - 0.4) * 0.55;

    this.leftWing.rotation.set(0.22, 0.28, flapShoulder);
    this.rightWing.rotation.set(0.22, -0.28, -flapShoulder);

    this.leftWingElbow.rotation.set(0, 0, flapElbow);
    this.rightWingElbow.rotation.set(0, 0, -flapElbow);

    this.leftArm.rotation.x = -0.48;
    this.rightArm.rotation.x = -0.48;
    this.leftLeg.rotation.x = 0.58;
    this.rightLeg.rotation.x = 0.58;

    this.bodyGroup.position.y = Math.sin(this.animTime * 7.0) * 0.16;
    this.bodyGroup.rotation.x = 0.25;
    this.jaw.rotation.x = 0;
  }

  animatePerching(dt) {
    this.leftWing.rotation.set(0.35, 0.2, -0.3);
    this.rightWing.rotation.set(0.35, -0.2, 0.3);
    this.leftWingElbow.rotation.set(0, 0, 0.4);
    this.rightWingElbow.rotation.set(0, 0, -0.4);

    this.leftArm.rotation.set(0.38, 0, 0);
    this.rightArm.rotation.set(0.38, 0, 0);
    this.leftLeg.rotation.set(-0.35, 0, 0);
    this.rightLeg.rotation.set(-0.35, 0, 0);

    this.bodyGroup.position.y = -0.16;
    this.bodyGroup.rotation.x = 0.1;
    this.jaw.rotation.x = 0;
  }

  animateWalking(dt) {
    const cycle = this.animTime * 6.0;

    this.leftArm.rotation.x = Math.sin(cycle) * 0.48;
    this.rightArm.rotation.x = -Math.sin(cycle) * 0.48;
    this.leftLeg.rotation.x = -Math.sin(cycle) * 0.52;
    this.rightLeg.rotation.x = Math.sin(cycle) * 0.52;

    this.bodyGroup.rotation.z = Math.sin(cycle) * 0.08;
    this.bodyGroup.position.y = Math.abs(Math.cos(cycle)) * 0.12;

    this.leftWing.rotation.z = -0.45 + Math.sin(cycle) * 0.15;
    this.rightWing.rotation.z = 0.45 - Math.sin(cycle) * 0.15;
    this.jaw.rotation.x = 0;
  }

  animateDrinking(dt) {
    this.leftArm.rotation.set(0.85, -0.4, 0);
    this.rightArm.rotation.set(0.85, 0.4, 0);

    const sip = Math.sin(this.animTime * 5.5);
    this.head.rotation.x = 0.22 + sip * 0.05;
    this.jaw.rotation.x = Math.max(0, sip * 0.18);

    this.leftWing.rotation.z = -0.55 + sip * 0.08;
    this.rightWing.rotation.z = 0.55 - sip * 0.08;
  }

  animateStretching(dt) {
    this.leftWing.rotation.set(0, 0, -1.35);
    this.rightWing.rotation.set(0, 0, 1.35);
    this.leftWingElbow.rotation.set(0, 0, -0.4);
    this.rightWingElbow.rotation.set(0, 0, 0.4);

    this.head.rotation.x = -0.42;
    this.jaw.rotation.x = 0.35;
    this.leftArm.rotation.x = 0.65;
    this.rightArm.rotation.x = 0.65;
    this.bodyGroup.rotation.x = -0.2;
  }

  animateHeatPanic(dt) {
    const fan = Math.sin(this.animTime * 22.0) * 0.7;
    this.leftWing.rotation.set(0.4, 0.5, fan);
    this.rightWing.rotation.set(0.4, -0.5, -fan);

    this.jaw.rotation.x = 0.25 + Math.sin(this.animTime * 14.0) * 0.1;
    this.head.rotation.set(0.1, Math.sin(this.animTime * 4.0) * 0.2, 0);
    this.bodyGroup.position.y = Math.sin(this.animTime * 8.0) * 0.08;
  }

  animateNapping(dt) {
    this.bodyGroup.position.y = -0.28;
    this.bodyGroup.rotation.set(0.1, 0, 0.15);

    this.leftWing.rotation.set(0.45, 0.2, -0.2);
    this.rightWing.rotation.set(0.45, -0.2, 0.2);
    this.leftWingElbow.rotation.set(0, 0, 0.5);
    this.rightWingElbow.rotation.set(0, 0, -0.5);

    this.leftLid.rotation.x = 0;
    this.rightLid.rotation.x = 0;

    this.head.rotation.set(0.35, 0.45, 0.1);
    this.jaw.rotation.x = 0;

    const napBreath = Math.sin(this.animTime * 1.4);
    this.torsoMesh.scale.set(0.92 + napBreath * 0.03, 1.15 + napBreath * 0.04, 0.95);
  }

  animateDangling(dt) {
    const flutter = Math.sin(this.animTime * 26.0) * 0.85;
    this.leftWing.rotation.z = flutter;
    this.rightWing.rotation.z = -flutter;

    const flail = Math.sin(this.animTime * 18.0) * 0.65;
    this.leftArm.rotation.set(flail, 0, flail * 0.35);
    this.rightArm.rotation.set(-flail, 0, -flail * 0.35);
    this.leftLeg.rotation.set(flail * 0.5, 0, 0);
    this.rightLeg.rotation.set(-flail * 0.5, 0, 0);

    this.head.rotation.set(-0.35, Math.sin(this.animTime * 8.0) * 0.35, 0);
    this.jaw.rotation.x = 0.28;
  }

  animateCelebration(dt) {
    this.celebrateFlip += dt * 5.0;
    if (this.celebrateFlip > Math.PI * 2) {
      this.celebrateFlip = 0;
    }
    this.bodyGroup.rotation.x = this.celebrateFlip;
    this.bodyGroup.position.y = Math.sin(this.celebrateFlip) * 0.8;

    this.leftWing.rotation.set(0, 0, -0.9 + Math.sin(this.animTime * 12.0) * 0.3);
    this.rightWing.rotation.set(0, 0, 0.9 - Math.sin(this.animTime * 12.0) * 0.3);
    this.jaw.rotation.x = 0.32;
  }
}
