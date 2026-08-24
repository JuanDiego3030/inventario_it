
  function saveLayout() {
    const positions = window.network.getPositions();
    const csrf = document.querySelector('[name=csrfmiddlewaretoken]') ? document.querySelector('[name=csrfmiddlewaretoken]').value : '{{ csrf_token }}';
    
    const btn = document.querySelector('button[onclick="saveLayout()"]');
    if(btn){
        btn.innerHTML = '<i class="fas fa-spinner fa-spin" style="margin-right:5px;"></i> Guardando...';
    }

    fetch('/inventario/redes/api/nodos/posiciones_bulk/', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-CSRFToken': csrf
      },
      body: JSON.stringify({ positions: positions })
    })
    .then(res => res.json())
    .then(data => {
      if(btn){
          btn.innerHTML = '<i class="fas fa-save" style="margin-right:5px;"></i> Guardar Diseño';
      }
      if (data.success) {
        alert("¡El diseño de la topología se ha guardado exitosamente!");
      } else {
        alert("Hubo un error al guardar: " + data.error);
      }
    })
    .catch(err => {
      if(btn){
          btn.innerHTML = '<i class="fas fa-save" style="margin-right:5px;"></i> Guardar Diseño';
      }
      alert("Error de red al guardar las posiciones.");
      console.error(err);
    });
  }
