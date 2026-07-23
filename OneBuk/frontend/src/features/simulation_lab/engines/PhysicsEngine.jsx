import React, { useEffect, useRef } from 'react';
import Matter from 'matter-js';

const PhysicsEngine = ({ schema, variableState }) => {
  const sceneRef = useRef(null);
  const engineRef = useRef(null);
  const renderRef = useRef(null);
  const runnerRef = useRef(null);
  const bodyMap = useRef({});

  useEffect(() => {
    if (!sceneRef.current || !schema) return;

    // 1. Setup Matter.js Engine
    const engine = Matter.Engine.create();
    const render = Matter.Render.create({
      element: sceneRef.current,
      engine: engine,
      options: {
        width: 800,
        height: 600,
        wireframes: false,
        background: 'transparent'
      }
    });

    // 2. Parse Schema and build world
    if (schema.world) {
      engine.world.gravity.y = schema.world.gravity_y !== undefined ? schema.world.gravity_y : 1;
      engine.world.gravity.x = schema.world.gravity_x !== undefined ? schema.world.gravity_x : 0;
    }

    const bodies = [];
    bodyMap.current = {};

    (schema.bodies || []).forEach(b => {
      let matterBody;
      const opts = {
        isStatic: b.isStatic || false,
        restitution: b.restitution !== undefined ? b.restitution : 0.2,
        friction: b.friction !== undefined ? b.friction : 0.1,
        render: {
          fillStyle: b.render_color || '#cccccc'
        }
      };

      if (b.type === 'circle') {
        matterBody = Matter.Bodies.circle(b.x, b.y, b.radius, opts);
      } else if (b.type === 'rectangle') {
        matterBody = Matter.Bodies.rectangle(b.x, b.y, b.width, b.height, opts);
      }

      if (matterBody) {
        bodyMap.current[b.id] = matterBody;
        bodies.push(matterBody);
      }
    });

    Matter.World.add(engine.world, bodies);

    // 3. Add Mouse Control
    const mouse = Matter.Mouse.create(render.canvas);
    const mouseConstraint = Matter.MouseConstraint.create(engine, {
      mouse: mouse,
      constraint: {
        stiffness: 0.2,
        render: { visible: false }
      }
    });
    Matter.World.add(engine.world, mouseConstraint);
    render.mouse = mouse; // Keep mouse in sync with render

    // 4. Run
    Matter.Render.run(render);
    const runner = Matter.Runner.create();
    Matter.Runner.run(runner, engine);

    // Save refs
    engineRef.current = engine;
    renderRef.current = render;
    runnerRef.current = runner;

    // Cleanup
    return () => {
      Matter.Render.stop(render);
      Matter.Runner.stop(runner);
      if (render.canvas) render.canvas.remove();
      Matter.World.clear(engine.world);
      Matter.Engine.clear(engine);
    };
  }, [schema]); // Only rebuild when schema changes, NOT on variable changes

  // Update variables dynamically without rebuilding the world
  useEffect(() => {
    if (!engineRef.current || !schema || !schema.variables) return;

    schema.variables.forEach(v => {
      const val = variableState[v.id] !== undefined ? variableState[v.id] : v.default;
      const actualVal = v.multiplier ? val * v.multiplier : val;

      if (v.target === 'world.gravity_y') {
        engineRef.current.world.gravity.y = actualVal;
      } else if (v.target.startsWith('bodies.')) {
        // e.g., bodies.ball.mass
        const parts = v.target.split('.');
        const bodyId = parts[1];
        const prop = parts[2];
        const body = bodyMap.current[bodyId];
        
        if (body) {
          if (prop === 'mass') Matter.Body.setMass(body, actualVal);
          else if (prop === 'restitution') body.restitution = actualVal;
          else if (prop === 'friction') body.friction = actualVal;
        }
      }
    });
  }, [variableState, schema]);

  return (
    <div style={{ 
      width: '800px', 
      height: '600px', 
      background: 'rgba(0,0,0,0.5)', 
      borderRadius: '24px',
      overflow: 'hidden',
      border: '1px solid rgba(255,255,255,0.1)',
      boxShadow: 'inset 0 0 50px rgba(0,0,0,0.5)'
    }}>
      <div ref={sceneRef} />
    </div>
  );
};

export default PhysicsEngine;
