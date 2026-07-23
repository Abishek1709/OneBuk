class CircuitSimulator {
    constructor() {
        this.slots = {
            battery: null,
            resistor: null
        };
        this.currentTask = null;
        this.setupEventListeners();
    }

    setupEventListeners() {
        const items = document.querySelectorAll('.sim-item');
        const slots = document.querySelectorAll('.sim-slot');

        items.forEach(item => {
            item.addEventListener('dragstart', (e) => {
                e.dataTransfer.setData('type', item.dataset.type);
                e.dataTransfer.setData('val', item.dataset.val);
                e.target.classList.add('dragging');
            });

            item.addEventListener('dragend', (e) => {
                e.target.classList.remove('dragging');
            });
        });

        slots.forEach(slot => {
            slot.addEventListener('dragover', (e) => {
                e.preventDefault();
                slot.classList.add('drag-over');
            });

            slot.addEventListener('dragleave', () => {
                slot.classList.remove('drag-over');
            });

            slot.addEventListener('drop', (e) => {
                e.preventDefault();
                slot.classList.remove('drag-over');
                
                const type = e.dataTransfer.getData('type');
                const val = parseFloat(e.dataTransfer.getData('val'));
                const slotType = slot.dataset.slot;

                if (slotType === 'battery' && type === 'Battery') {
                    this.slots.battery = val;
                    slot.innerHTML = `${val}V Battery`;
                    slot.style.borderStyle = 'solid';
                    slot.style.borderColor = 'var(--primary)';
                } else if (slotType === 'resistor' && type === 'Resistor') {
                    this.slots.resistor = val;
                    slot.innerHTML = `${val}Ω Resistor`;
                    slot.style.borderStyle = 'solid';
                    slot.style.borderColor = 'var(--secondary)';
                }
                
                this.calculateCircuit();
            });
        });
    }

    calculateCircuit() {
        const meter = document.getElementById('current-meter');
        if (this.slots.battery && this.slots.resistor) {
            const current = (this.slots.battery / this.slots.resistor).toFixed(2);
            meter.innerText = `${current} A`;
            return parseFloat(current);
        }
        meter.innerText = '0.00 A';
        return 0;
    }

    validate(targetCurrent) {
        if (!this.slots.battery || !this.slots.resistor) {
            return { correct: false, error_tag: 'incomplete_circuit' };
        }

        const current = this.calculateCircuit();
        const diff = Math.abs(current - targetCurrent);

        if (diff < 0.05) {
            return { correct: true, current: current };
        } else {
            // Diagnostic Logic
            let errorTag = 'calculation_error';
            if (this.slots.battery === 10 && this.slots.resistor === 10) {
                // If they picked the wrong resistor (10 instead of 5)
                errorTag = 'resistance_doubled_error';
            } else if (this.slots.battery / this.slots.resistor === 0.5) {
                errorTag = 'inverse_relation_misconception';
            }
            
            return { correct: false, current: current, error_tag: errorTag };
        }
    }

    reset() {
        this.slots = { battery: null, resistor: null };
        const slots = document.querySelectorAll('.sim-slot');
        slots.forEach(s => {
            if (s.dataset.slot === 'battery') s.innerHTML = 'Battery Slot';
            if (s.dataset.slot === 'resistor') s.innerHTML = 'Resistor Slot';
            s.style.borderStyle = 'dashed';
            s.style.borderColor = 'rgba(255, 255, 255, 0.2)';
        });
        document.getElementById('current-meter').innerText = '0.00 A';
    }
}

// Global instance
window.circuitSim = new CircuitSimulator();
