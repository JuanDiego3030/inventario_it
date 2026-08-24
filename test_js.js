const options = {
  interaction: {
    hover: true,
    navigationButtons: false,
    keyboard: true
  },
  locale: 'es',
  locales: {
    es: {
      edit: 'Editar',
      del: 'Eliminar Selección',
      back: 'Atrás',
      addNode: 'Nuevo Nodo',
      addEdge: 'Conectar Equipos',
      editNode: 'Editar Nodo',
      editEdge: 'Editar Enlace',
      addDescription: 'Haz clic en el mapa para colocar el nodo.',
      edgeDescription: 'Haz clic en un equipo y arrastra hacia otro para unirlos.',
      editEdgeDescription: 'Arrastra el extremo hacia otro equipo.',
      createEdgeError: 'No puedes conectar el equipo a sí mismo.',
      deleteClusterError: 'No se pueden eliminar grupos.',
      editClusterError: 'No se pueden editar grupos.'
    }
  },
  manipulation: {
    enabled: true,
  }
};
