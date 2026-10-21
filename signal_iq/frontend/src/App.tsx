import React, { useState } from 'react';
import Dashboard from './pages/Dashboard';
import IntersectionDetail from './pages/IntersectionDetail';
import { Intersection } from './data/intersections';

function App() {
  const [selectedIntersection, setSelectedIntersection] = useState<Intersection | null>(null);

  return (
    <div>
      {selectedIntersection ? (
        <IntersectionDetail
          intersection={selectedIntersection}
          onBack={() => setSelectedIntersection(null)}
        />
      ) : (
        <Dashboard onSelect={setSelectedIntersection} />
      )}
    </div>
  );
}

export default App;