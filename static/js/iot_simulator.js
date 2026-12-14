// OptiStock IoT Smart Shelf & RFID Edge Sensor Live Simulator

document.addEventListener('DOMContentLoaded', () => {
  initIoTSimulator();
});

function initIoTSimulator() {
  const container = document.getElementById('iotSensorsContainer');
  if (!container) return;

  const sensorCards = document.querySelectorAll('.iot-live-card');

  // Random real-time weight fluctuations simulation
  setInterval(() => {
    sensorCards.forEach(card => {
      const weightEl = card.querySelector('.sensor-weight-val');
      const unitsEl = card.querySelector('.sensor-units-val');
      const progressEl = card.querySelector('.sensor-progress-bar');
      const statusBadge = card.querySelector('.sensor-status-badge');

      if (!weightEl || !unitsEl) return;

      let currentUnits = parseFloat(unitsEl.getAttribute('data-units') || '20');
      
      // 20% chance of a customer taking 1 or 2 items from shelf
      if (Math.random() < 0.20 && currentUnits > 2) {
        const decrement = Math.random() > 0.7 ? 2 : 1;
        currentUnits = Math.max(0, currentUnits - decrement);
        unitsEl.setAttribute('data-units', currentUnits);
        unitsEl.textContent = `${currentUnits} units`;

        const unitWeight = parseFloat(card.getAttribute('data-unit-weight') || '1.0');
        const totalWeight = (currentUnits * unitWeight).toFixed(2);
        weightEl.textContent = `${totalWeight} kg`;

        const maxCapacity = parseFloat(card.getAttribute('data-max-capacity') || '50');
        const percentage = Math.min(100, Math.round((currentUnits / maxCapacity) * 100));
        
        if (progressEl) {
          progressEl.style.width = `${percentage}%`;
          if (percentage < 20) {
            progressEl.className = 'progress-bar bg-danger';
          } else if (percentage < 45) {
            progressEl.className = 'progress-bar bg-warning';
          } else {
            progressEl.className = 'progress-bar bg-success';
          }
        }

        // Trigger flash highlight
        card.style.borderColor = 'rgba(6, 182, 212, 0.9)';
        setTimeout(() => {
          card.style.borderColor = 'rgba(255, 255, 255, 0.08)';
        }, 800);
      }
    });
  }, 3500);
}
