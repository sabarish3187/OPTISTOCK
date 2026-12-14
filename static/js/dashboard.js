// OptiStock Interactive Dashboard Engine (Chart.js + Dynamic AJAX)

let forecastChart = null;
let stockDemandChart = null;

document.addEventListener('DOMContentLoaded', () => {
  initDashboard();
});

function initDashboard() {
  const productPills = document.querySelectorAll('.product-pill-btn');
  if (productPills.length > 0) {
    // Select first product by default
    const firstId = productPills[0].getAttribute('data-product-id');
    loadProductForecast(firstId);

    productPills.forEach(pill => {
      pill.addEventListener('click', function() {
        productPills.forEach(p => p.classList.remove('active'));
        this.classList.add('active');
        const prodId = this.getAttribute('data-product-id');
        loadProductForecast(prodId);
      });
    });
  }

  // Stock vs Demand Overview Bar Chart
  initStockDemandBarChart();

  // 1-Click Demo Data Loader Button
  const demoBtn = document.getElementById('loadDemoDataBtn');
  if (demoBtn) {
    demoBtn.addEventListener('click', async (e) => {
      e.preventDefault();
      demoBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Loading Demo Store...';
      demoBtn.disabled = true;

      try {
        const res = await fetch('/api/load-demo-data', { method: 'POST' });
        const data = await res.json();
        if (res.ok) {
          window.location.reload();
        } else {
          alert('Error loading demo data: ' + (data.message || 'Unknown error'));
          demoBtn.innerHTML = '<i class="bi bi-magic me-1"></i> Load Demo Supermarket Data';
          demoBtn.disabled = false;
        }
      } catch (err) {
        alert('Network error while loading demo data.');
        demoBtn.innerHTML = '<i class="bi bi-magic me-1"></i> Load Demo Supermarket Data';
        demoBtn.disabled = false;
      }
    });
  }
}

// Fetch forecast data and render interactive Line Chart
async function loadProductForecast(productId) {
  const chartWrapper = document.getElementById('forecastChartCanvas');
  const detailsTitle = document.getElementById('selectedProductTitle');
  const detailsBadge = document.getElementById('selectedProductBadge');
  const detailsCategory = document.getElementById('selectedProductCategory');
  const detailsModel = document.getElementById('selectedProductModel');

  if (!chartWrapper) return;

  try {
    const response = await fetch(`/api/forecast-data/${productId}`);
    if (!response.ok) throw new Error('Failed to load forecast data');
    const data = await response.json();

    if (detailsTitle) detailsTitle.textContent = data.product_name;
    if (detailsCategory) detailsCategory.textContent = data.category;
    if (detailsModel) detailsModel.textContent = `Engine: ${data.model_used}`;

    if (detailsBadge && data.alert) {
      if (data.alert.alert_type === 'RESTOCK_SOON') {
        detailsBadge.className = 'badge-restock';
        detailsBadge.innerHTML = `<span class="pulse-dot"></span> Restock Soon (${data.alert.days_of_supply}d left)`;
      } else if (data.alert.alert_type === 'OVERSTOCK_RISK') {
        detailsBadge.className = 'badge-overstock';
        detailsBadge.innerHTML = `<i class="bi bi-exclamation-triangle"></i> Overstock Risk (${data.alert.days_of_supply}d supply)`;
      } else {
        detailsBadge.className = 'badge-optimal';
        detailsBadge.innerHTML = `<i class="bi bi-check-circle"></i> Optimal Stock (${data.alert.days_of_supply}d supply)`;
      }
    }

    renderForecastLineChart(data);

  } catch (error) {
    console.error('Error fetching product forecast:', error);
  }
}

function renderForecastLineChart(data) {
  const ctx = document.getElementById('forecastChartCanvas').getContext('2d');

  // Combine historical and forecast labels
  const histLabels = data.historical.labels.slice(-14); // show last 14 historical days
  const histValues = data.historical.values.slice(-14);
  const forecastLabels = data.forecast.labels;
  const forecastValues = data.forecast.values;
  const upperBounds = data.forecast.upper_bounds;
  const lowerBounds = data.forecast.lower_bounds;

  const allLabels = [...histLabels, ...forecastLabels];
  
  // Historical data series padded with nulls for forecast period
  const histSeries = [...histValues, ...Array(forecastLabels.length).fill(null)];
  
  // Connect the last historical point with the first forecast point
  const lastHistVal = histValues.length > 0 ? histValues[histValues.length - 1] : 0;
  const forecastSeries = [...Array(histLabels.length - 1).fill(null), lastHistVal, ...forecastValues];
  const upperSeries = [...Array(histLabels.length - 1).fill(null), lastHistVal, ...upperBounds];
  const lowerSeries = [...Array(histLabels.length - 1).fill(null), lastHistVal, ...lowerBounds];

  if (forecastChart) {
    forecastChart.destroy();
  }

  // Gradients for charts
  const histGradient = ctx.createLinearGradient(0, 0, 0, 350);
  histGradient.addColorStop(0, 'rgba(56, 189, 248, 0.25)');
  histGradient.addColorStop(1, 'rgba(56, 189, 248, 0.0)');

  const forecastGradient = ctx.createLinearGradient(0, 0, 0, 350);
  forecastGradient.addColorStop(0, 'rgba(99, 102, 241, 0.35)');
  forecastGradient.addColorStop(1, 'rgba(99, 102, 241, 0.0)');

  forecastChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels: allLabels,
      datasets: [
        {
          label: 'Upper Confidence (80%)',
          data: upperSeries,
          borderColor: 'transparent',
          backgroundColor: 'rgba(99, 102, 241, 0.12)',
          fill: '+1',
          pointRadius: 0,
          tension: 0.35
        },
        {
          label: 'Lower Confidence (80%)',
          data: lowerSeries,
          borderColor: 'transparent',
          backgroundColor: 'transparent',
          fill: false,
          pointRadius: 0,
          tension: 0.35
        },
        {
          label: 'Historical Sales',
          data: histSeries,
          borderColor: '#38bdf8',
          backgroundColor: histGradient,
          borderWidth: 2.5,
          fill: true,
          pointBackgroundColor: '#38bdf8',
          pointRadius: 3,
          pointHoverRadius: 6,
          tension: 0.3
        },
        {
          label: 'Predicted Demand (Prophet ML)',
          data: forecastSeries,
          borderColor: '#818cf8',
          backgroundColor: forecastGradient,
          borderWidth: 3,
          borderDash: [5, 4],
          fill: true,
          pointBackgroundColor: '#6366f1',
          pointBorderColor: '#ffffff',
          pointBorderWidth: 1.5,
          pointRadius: 4,
          pointHoverRadius: 7,
          tension: 0.35
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: {
        mode: 'index',
        intersect: false
      },
      animation: {
        duration: 1100,
        easing: 'easeOutQuart'
      },
      plugins: {
        legend: {
          position: 'top',
          labels: {
            color: '#94a3b8',
            usePointStyle: true,
            boxWidth: 8,
            filter: function(item) {
              return !item.text.includes('Lower Confidence');
            }
          }
        },
        tooltip: {
          backgroundColor: 'rgba(15, 23, 42, 0.95)',
          titleColor: '#fff',
          bodyColor: '#cbd5e1',
          borderColor: 'rgba(255, 255, 255, 0.1)',
          borderWidth: 1,
          padding: 12,
          boxPadding: 6,
          callbacks: {
            label: function(context) {
              let label = context.dataset.label || '';
              if (label.includes('Lower Confidence')) return '';
              if (context.parsed.y !== null) {
                return `${label}: ${context.parsed.y} units`;
              }
              return '';
            }
          }
        }
      },
      scales: {
        x: {
          grid: {
            color: 'rgba(255, 255, 255, 0.05)'
          },
          ticks: {
            color: '#64748b',
            maxRotation: 45
          }
        },
        y: {
          grid: {
            color: 'rgba(255, 255, 255, 0.05)'
          },
          ticks: {
            color: '#64748b'
          },
          title: {
            display: true,
            text: 'Units Sold / Predicted',
            color: '#64748b'
          },
          beginAtZero: true
        }
      }
    }
  });
}

function initStockDemandBarChart() {
  const ctx = document.getElementById('stockDemandBarCanvas');
  if (!ctx) return;

  // Read data attributes embedded in template
  const rawDataElement = document.getElementById('stockDemandDataContainer');
  if (!rawDataElement) return;

  try {
    const chartData = JSON.parse(rawDataElement.textContent);

    stockDemandChart = new Chart(ctx.getContext('2d'), {
      type: 'bar',
      data: {
        labels: chartData.labels,
        datasets: [
          {
            label: 'Current In-Store Inventory',
            data: chartData.current_stock,
            backgroundColor: 'rgba(56, 189, 248, 0.8)',
            borderColor: '#38bdf8',
            borderWidth: 1,
            borderRadius: 6
          },
          {
            label: 'Predicted 14-Day Demand',
            data: chartData.predicted_demand,
            backgroundColor: 'rgba(99, 102, 241, 0.8)',
            borderColor: '#6366f1',
            borderWidth: 1,
            borderRadius: 6
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: {
          duration: 1200,
          easing: 'easeOutQuart'
        },
        plugins: {
          legend: {
            position: 'top',
            labels: {
              color: '#94a3b8',
              usePointStyle: true
            }
          },
          tooltip: {
            backgroundColor: 'rgba(15, 23, 42, 0.95)',
            borderColor: 'rgba(255, 255, 255, 0.1)',
            borderWidth: 1,
            padding: 12
          }
        },
        scales: {
          x: {
            grid: { color: 'rgba(255, 255, 255, 0.04)' },
            ticks: { color: '#94a3b8', font: { size: 11 } }
          },
          y: {
            grid: { color: 'rgba(255, 255, 255, 0.05)' },
            ticks: { color: '#64748b' },
            beginAtZero: true,
            title: { display: true, text: 'Quantity (Units)', color: '#64748b' }
          }
        }
      }
    });
  } catch (e) {
    console.error('Error rendering stock vs demand bar chart:', e);
  }
}

// Resolve restock alert action with slide-out effect
async function resolveAlert(alertId, btnElement) {
  try {
    btnElement.disabled = true;
    btnElement.innerHTML = '<span class="spinner-border spinner-border-sm"></span>';
    
    const response = await fetch(`/api/resolve-alert/${alertId}`, { method: 'POST' });
    if (response.ok) {
      const card = btnElement.closest('.alert-card-item') || btnElement.closest('tr');
      if (card) {
        card.style.transition = 'all 0.5s ease';
        card.style.opacity = '0';
        card.style.transform = 'translateX(50px)';
        setTimeout(() => card.remove(), 500);
      }
    } else {
      alert('Could not update alert status.');
      btnElement.disabled = false;
      btnElement.textContent = 'Restock Order Placed';
    }
  } catch (err) {
    alert('Network error updating alert.');
    btnElement.disabled = false;
  }
}
