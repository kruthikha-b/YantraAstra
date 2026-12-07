import React, { createContext, useContext, useEffect, useState } from 'react';
import { api } from '../api/client';
import { useAuth } from './AuthContext';
import type { Plant } from '../types';

interface PlantContextType {
  plants: Plant[];
  selectedPlantId: number | null;
  selectedPlant: Plant | null;
  setSelectedPlantId: (id: number | null) => void;
  isLoading: boolean;
  refreshPlants: () => Promise<void>;
}

const PlantContext = createContext<PlantContextType | undefined>(undefined);

export const PlantProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, user } = useAuth();
  const [plants, setPlants] = useState<Plant[]>([]);
  const [selectedPlantId, setSelectedPlantId] = useState<number | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);

  const fetchPlants = async () => {
    if (!isAuthenticated || !user) {
      setPlants([]);
      setSelectedPlantId(null);
      return;
    }
    setIsLoading(true);
    try {
      const res = await api.plants.list(1, 50);
      const list = res.items || [];
      setPlants(list);
      setSelectedPlantId((prev) => {
        if (list.length === 0) return null;
        if (prev !== null && list.some((p) => p.id === prev)) return prev;
        return list[0].id;
      });
    } catch (err) {
      console.warn('Could not load plants list:', err);
      setPlants([]);
      setSelectedPlantId(null);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    // Reset plant selection whenever the authenticated user changes
    setPlants([]);
    setSelectedPlantId(null);
    fetchPlants();
  }, [isAuthenticated, user?.id]);

  const selectedPlant = plants.find((p) => p.id === selectedPlantId) || null;

  return (
    <PlantContext.Provider
      value={{
        plants,
        selectedPlantId,
        selectedPlant,
        setSelectedPlantId,
        isLoading,
        refreshPlants: fetchPlants,
      }}
    >
      {children}
    </PlantContext.Provider>
  );
};

export const usePlant = (): PlantContextType => {
  const context = useContext(PlantContext);
  if (!context) {
    throw new Error('usePlant must be used within a PlantProvider');
  }
  return context;
};
