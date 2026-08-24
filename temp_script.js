460:<script>
461-  function openModal(id) { document.getElementById(id).classList.add('active'); document.body.style.overflow = 'hidden'; }
462-  function closeModal(id) { document.getElementById(id).classList.remove('active'); document.body.style.overflow = ''; }
463-
464-  // ── Inicialización Vis.js ───────────────────────────────────────────
465-  document.addEventListener("DOMContentLoaded", function () {
466-    const rawNodes = [
467-      % for n in nodos %
468-      {
469-        id: { n.id },
470-        label: "{ n.nombre|escapejs }",
471-        title: "Tipo: { n.tipo_dispositivo|escapejs }<br>IP: { n.ip_address|default:'-'|escapejs }<br>VLAN: { n.vlan|default:'-'|escapejs }",
472-        tipo: "{ n.tipo_dispositivo|escapejs }",
473-        ip: "{ n.ip_address|default:''|escapejs }",
474-        vlan: "{ n.vlan|default:''|escapejs }",
475-        ubi: "{ n.ubicacion|default:''|escapejs }",
476-        empId: "{ n.empresa_id|default:'' }",
477-        notas: "{ n.notas|default:''|escapejs }"
478-      }% if not forloop.last %,% endif %
479-      % endfor %
480-    ];
481-
482-    const rawEdges = [
483-      % for e in enlaces %
484-      {
485-        id: "e{ e.id }",
486-        from: { e.origen.id },
487-        to: { e.destino.id },
488-        label: "{ e.etiqueta|default:''|escapejs }",
489-        font: { align: "top" }
490-      }% if not forloop.last %,% endif %
491-      % endfor %
492-    ];
493-
494-    function getIconCode(tipo) {
495-      switch (tipo.toLowerCase()) {
496-        case 'router': return '\uf207'; // fa-route
497-        case 'switch': return '\uf233'; // fa-server
498-        case 'firewall': return '\uf3ed'; // fa-shield-halved
499-        case 'access point': return '\uf1eb'; // fa-wifi
500-        case 'servidor': return '\uf233'; // fa-server
501-        case 'vlan': return '\uf0e8'; // fa-sitemap
502-        default: return '\uf108'; // fa-desktop
503-      }
504-    }
505-
506-    const nodesData = rawNodes.map(n => ({
507-      id: n.id,
508-      label: n.label,
509-      title: n.title,
510-      shape: 'icon',
511-      icon: {
512-        face: '"Font Awesome 6 Free"',
513-        code: getIconCode(n.tipo),
514-        size: 50,
515-        color: '#38bdf8',
516-        weight: "900"
517-      },
518-      font: { color: '#ffffff' },
519-      ip: n.ip,
520-      vlan: n.vlan,
521-      ubi: n.ubi,
522-      empId: n.empId,
523-      notas: n.notas
524-    }));
525-
526-    window.nodesDataSet = new vis.DataSet(nodesData);
527-    const edges = new vis.DataSet(rawEdges);
528-
529-    const container = document.getElementById('topology-network');
530-    const data = { nodes: window.nodesDataSet, edges: edges };
531-    const options = {
532-      physics: {
533-        stabilization: true,
534-        barnesHut: { gravitationalConstant: -3000, springLength: 150 }
535-      },
536-      edges: {
537-        color: '#64748b',
538-        arrows: { to: { enabled: true, scaleFactor: 0.5 } },
539-        smooth: { type: 'continuous' }
540-      },
541-      interaction: {
542-        hover: true,
543-        navigationButtons: false,
544-        keyboard: true
545-      },
546-      locale: 'es',
547-      locales: {
548-        es: {
549-          edit: 'Editar',
550-          del: 'Eliminar Selección',
551-          back: 'Atrás',
552-          addNode: 'Nuevo Dispositivo',
553-          addEdge: 'Conectar Equipos',
554-          editNode: 'Editar Dispositivo',
555-          editEdge: 'Editar Conexión',
556-          addDescription: 'Haz clic en el mapa para colocar el dispositivo.',
557-          edgeDescription: 'Haz clic en un equipo y arrastra hacia otro para unirlos.',
558-          editEdgeDescription: 'Arrastra el extremo hacia otro equipo.',
559-          createEdgeError: 'No puedes conectar el equipo a sí mismo.',
560-          deleteClusterError: 'No se pueden eliminar grupos.',
561-          editClusterError: 'No se pueden editar grupos.'
562-        }
563-      },
564-      manipulation: {
565-        enabled: true,
566-        addNode: function (data, callback) {
567-          openModal('modalNuevo');
568-          callback(null);
569-        },
570-        addEdge: function (data, callback) {
571-          if (data.from === data.to) {
572-            callback(null); return;
573-          }
574-          
575-          window.graphEdgeCallback = callback;
576-          window.graphEdgeData = data;
577-          
578-          document.getElementById('graphEdgeLabel').value = '';
579-          openModal('modalGraphAddEdge');
580-          document.getElementById('graphEdgeLabel').focus();
581-        },
582-        deleteEdge: function (data, callback) {
583-          if (data.edges && data.edges.length > 0) {
584-            window.graphEdgeCallback = callback;
585-            window.graphEdgeData = data;
586-            openModal('modalGraphDeleteEdge');
587-          } else {
588-            callback(null);
589-          }
590-        }
591-      }
592-    };
593-
594-    window.network = new vis.Network(container, data, options);
595-  });
596-
597-  window.editSelectedNode = function() {
598-    if (!window.network) return;
599-    const selection = window.network.getSelection();
600-    if (selection.nodes.length === 1) {
601-      const nodeId = selection.nodes[0];
602-      const n = window.nodesDataSet.get(nodeId);
603-      if (n) {
604-        openEditModal(n.id, n.label, n.tipo, n.ip, n.vlan, n.ubi, n.empId, n.notas);
605-      }
606-    } else if (selection.edges.length === 1) {
607-      alert("La edición de enlaces se realiza eliminando y volviendo a crear el enlace.");
608-    } else {
609-      alert("Por favor, selecciona un dispositivo para editar.");
610-    }
611-  };
612-
613-  // Funciones para los modales gráficos
614-  function cancelGraphAddEdge() {
615-    closeModal('modalGraphAddEdge');
616-    if (window.graphEdgeCallback) window.graphEdgeCallback(null);
617-  }
618-
619-  function confirmGraphAddEdge() {
620-    let etiqueta = document.getElementById('graphEdgeLabel').value.trim();
621-    let data = window.graphEdgeData;
622-    let callback = window.graphEdgeCallback;
623-    
624-    closeModal('modalGraphAddEdge');
625-    
626-    fetch("% url 'netdoc_api_enlace_crear' %", {
627-      method: 'POST',
628-      headers: {
629-        'Content-Type': 'application/json',
630-        'X-CSRFToken': '{ csrf_token }'
631-      },
632-      body: JSON.stringify({
633-        origen: data.from,
634-        destino: data.to,
635-        etiqueta: etiqueta
636-      })
637-    })
638-    .then(r => r.json())
639-    .then(res => {
640-      if (res.success) {
641-        data.id = "e" + res.id;
642-        data.label = res.etiqueta;
643-        callback(data);
644-      } else {
645-        alert("Error: " + res.error);
646-        callback(null);
647-      }
648-    })
649-    .catch(e => {
650-      alert("Error al conectar");
651-      callback(null);
652-    });
653-  }
654-
655-  function cancelGraphDeleteEdge() {
656-    closeModal('modalGraphDeleteEdge');
657-    if (window.graphEdgeCallback) window.graphEdgeCallback(null);
658-  }
659-
660-  function confirmGraphDeleteEdge() {
661-    let data = window.graphEdgeData;
662-    let callback = window.graphEdgeCallback;
663-    
664-    closeModal('modalGraphDeleteEdge');
665-    
666-    const edgeIdFull = data.edges[0];
667-    const realId = edgeIdFull.replace('e', '');
668-    
669-    fetch(`/inventario/redes/api/enlaces/${realId}/eliminar/`, {
670-      method: 'POST',
671-      headers: { 'X-CSRFToken': '{ csrf_token }' }
672-    })
673-    .then(r => r.json())
674-    .then(res => {
675-      if (res.success) {
676-        callback(data);
677-      } else {
678-        alert("Error al eliminar.");
679-        callback(null);
680-      }
681-    });
682-  }
683-
684-  function openEditModal(pk, nombre, tipo, ip, vlan, ubi, empId, notas) {
685-    document.getElementById('formEditar').action = '/inventario/redes/' + pk + '/editar/';
686-    document.getElementById('edit_nombre').value = nombre;
687-    document.getElementById('edit_tipo_dispositivo').value = tipo;
688-    document.getElementById('edit_ip_address').value = ip;
689-    document.getElementById('edit_vlan').value = vlan;
690-    document.getElementById('edit_ubicacion').value = ubi;
691-    document.getElementById('edit_empresa').value = empId;
692-    document.getElementById('edit_notas').value = notas;
693-    openModal('modalEditar');
694-  }
695-
696-  function openDeleteModal(pk, nombre) {
697-    document.getElementById('formEliminar').action = '/inventario/redes/' + pk + '/eliminar/';
698-    document.getElementById('del_nombre').textContent = nombre;
699-    openModal('modalEliminar');
700-  }
701-</script>
702-% endblock %
