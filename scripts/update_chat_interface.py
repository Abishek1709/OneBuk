path = r'C:\Users\91861\.gemini\antigravity\scratch\OneBuk\OneBuk\frontend\src\components\ChatInterface.jsx'
with open(path, 'r', encoding='utf-8') as f:
    content = f.read()

target1 = '''      let circuitState = null;
      try {
        const circuitKeywords = /\\b(circuit|lab|bench|bulb|battery|voltage|resistor|switch|wire|component|led|fuse|burn|bust|blow|melt|reading|current|ammeter|voltmeter|power|short|not working)\\b/i;
        if (circuitKeywords.test(input)) {
          const storedCircuit = localStorage.getItem('last_circuit_state');
          if (storedCircuit) circuitState = JSON.parse(storedCircuit);
        }
      } catch (e) {}'''

replacement1 = '''      let circuitState = null;
      try {
        const isCircuitContext = conceptId?.startsWith('EC') || activeContext?.topicId?.includes('electr') || activeContext?.topicId?.includes('circuit');
        if (isCircuitContext) {
          const circuitKeywords = /\\b(circuit|lab|bench|bulb|battery|voltage|resistor|switch|wire|component|led|fuse|burn|bust|blow|melt|reading|current|ammeter|voltmeter|power|short)\\b/i;
          if (circuitKeywords.test(input)) {
            const storedCircuit = localStorage.getItem('last_circuit_state');
            if (storedCircuit) circuitState = JSON.parse(storedCircuit);
          }
        }
      } catch (e) {}'''

target2 = '''                  {msg.stage1.recalled_memories && msg.stage1.recalled_memories.length > 0 && (
                    <div style={{
                      marginTop: '0.45rem',
                      padding: '4px 8px',
                      background: 'rgba(168, 85, 247, 0.10)',
                      border: '1px solid rgba(168, 85, 247, 0.25)',
                      borderRadius: '6px',
                      fontSize: '0.72rem',
                      color: '#c084fc',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '5px'
                    }}>
                      <span>🧠</span>
                      <span style={{ fontWeight: 700 }}>Memory Recall:</span>
                      <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                        {msg.stage1.recalled_memories[0]}
                      </span>
                    </div>
                  )}'''

replacement2 = '''                  {msg.stage1.recalled_memories && msg.stage1.recalled_memories.length > 0 && (() => {
                    const mem = msg.stage1.recalled_memories[0];
                    const isCircuitMem = mem.includes('Circuit') || mem.includes('battery') || mem.includes('resistor') || mem.includes('burnout') || mem.includes('Ω') || mem.includes('OVERCURRENT');
                    const isCurrentCircuit = conceptId?.startsWith('EC') || activeContext?.topicId?.includes('electr') || activeContext?.topicId?.includes('circuit');
                    if (isCircuitMem && !isCurrentCircuit) return null;
                    return (
                      <div style={{
                        marginTop: '0.45rem',
                        padding: '4px 8px',
                        background: 'rgba(168, 85, 247, 0.10)',
                        border: '1px solid rgba(168, 85, 247, 0.25)',
                        borderRadius: '6px',
                        fontSize: '0.72rem',
                        color: '#c084fc',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '5px'
                      }}>
                        <span>🧠</span>
                        <span style={{ fontWeight: 700 }}>Memory Recall:</span>
                        <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                          {mem}
                        </span>
                      </div>
                    );
                  })()}'''

target1_lf = target1.replace('\r\n', '\n')
replacement1_lf = replacement1.replace('\r\n', '\n')
target2_lf = target2.replace('\r\n', '\n')
replacement2_lf = replacement2.replace('\r\n', '\n')
content_lf = content.replace('\r\n', '\n')

assert target1_lf in content_lf, "Target 1 not found in ChatInterface.jsx"
assert target2_lf in content_lf, "Target 2 not found in ChatInterface.jsx"

content_lf = content_lf.replace(target1_lf, replacement1_lf, 1)
content_lf = content_lf.replace(target2_lf, replacement2_lf, 1)

with open(path, 'w', encoding='utf-8') as f:
    f.write(content_lf)

print("SUCCESS: ChatInterface.jsx updated with scoped circuit state and memory filtering")
