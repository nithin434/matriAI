"use client"

import { useState, useEffect } from "react"
import { Heart, Search, Loader2, AlertCircle, Users } from "lucide-react"
import SearchPreferencesForm from "@/components/search-preferences-form"
import MatchCard from "@/components/match-card"
import HealthBadge from "@/components/health-badge"
import AnalyticsPanel from "@/components/analytics-panel"
import ActiveFilters from "@/components/active-filters"
import PipelineIndicator from "@/components/pipeline-indicator"
import ProfileDropdown from "@/components/profile-dropdown"
import ProfileComparison from "@/components/profile-comparison"
import SuggestionsSidebar from "@/components/suggestions-sidebar"
import ProfileModal from "@/components/profile-modal"

const API_BASE_URL = "http://localhost:8000"

interface Match {
  _id: string
  Age: number
  Gender: string
  Caste?: string
  Sect?: string
  State?: string
  Marital_Status?: string
  content?: string
}

interface SearchParams {
  gender?: string
  same_gender?: boolean
  age_range?: [number, number]
  caste?: string
  sect?: string
  marital_status?: string
  state?: string
  preference?: string
  user_id?: string
  age_tolerance?: number
}

export default function Home() {
  const [searchParams, setSearchParams] = useState<SearchParams>({})
  const [matches, setMatches] = useState<Match[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [totalCandidates, setTotalCandidates] = useState(0)
  const [currentUserId, setCurrentUserId] = useState<string | null>(null)
  const [viewStartTimes, setViewStartTimes] = useState<Record<string, number>>({})
  const [isPersonalized, setIsPersonalized] = useState(false)
  const [pipelineData, setPipelineData] = useState<any>(null)
  const [selectedProfiles, setSelectedProfiles] = useState<string[]>([])
  const [allFilteredProfiles, setAllFilteredProfiles] = useState<any[]>([])
  const [selectedProfile, setSelectedProfile] = useState<any | null>(null)
  const [isModalOpen, setIsModalOpen] = useState(false)

  useEffect(() => {
    const checkHealth = async () => {
      try {
        const response = await fetch(`${API_BASE_URL}/health`)
        if (!response.ok) {
          console.warn("[v0] API health check failed")
        }
      } catch (err) {
        console.warn("[v0] Cannot connect to API at", API_BASE_URL)
      }
    }
    checkHealth()
    
    // Load saved user ID
    const savedUserId = localStorage.getItem("matriAI_user_id")
    if (savedUserId) {
      setCurrentUserId(savedUserId)
    }
  }, [])

  const trackProfileView = async (viewedProfileId: string, timeSpent: number, interactionType: string = "view") => {
    if (!currentUserId) return

    try {
      await fetch(`${API_BASE_URL}/analytics/track`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          viewer_id: currentUserId,
          viewed_profile_id: viewedProfileId,
          time_spent_seconds: Math.round(timeSpent),
          interaction_type: interactionType,
        }),
      })
      console.log("[Analytics] Tracked view:", viewedProfileId, timeSpent, "seconds")
    } catch (err) {
      console.error("[Analytics] Failed to track view:", err)
    }
  }

  const handleProfileView = (profileId: string) => {
    const now = Date.now()
    setViewStartTimes((prev) => ({ ...prev, [profileId]: now }))
  }

  const handleProfileLeave = (profileId: string) => {
    const startTime = viewStartTimes[profileId]
    if (startTime) {
      const timeSpent = (Date.now() - startTime) / 1000
      if (timeSpent > 1) {
        // Only track if viewed for more than 1 second
        trackProfileView(profileId, timeSpent, "view")
      }
      setViewStartTimes((prev) => {
        const updated = { ...prev }
        delete updated[profileId]
        return updated
      })
    }
  }

  const handleSearch = async (params: SearchParams) => {
    setSearchParams(params)
    setLoading(true)
    setError(null)

    // Update current user ID if provided
    if (params.user_id) {
      setCurrentUserId(params.user_id)
      localStorage.setItem("matriAI_user_id", params.user_id)
    }

    try {
      // Use advanced 3-stage pipeline if user_id is available
      const useAdvanced = params.user_id && currentUserId
      let url = ""

      if (useAdvanced) {
        const queryParams = new URLSearchParams()
        queryParams.append("user_id", params.user_id)
        queryParams.append("top_k", "10")
        url = `${API_BASE_URL}/match/advanced?${queryParams.toString()}`
        console.log("[v0] Fetching advanced 3-stage matches from:", url)
      } else {
        const queryParams = new URLSearchParams()

        // Add optional parameters only if they have values
        if (params.preference) queryParams.append("query", params.preference)
        if (params.user_id) queryParams.append("user_id", params.user_id)
        if (params.gender) queryParams.append("gender", params.gender)
        if (params.same_gender) queryParams.append("same_gender", "true")
        if (params.caste) queryParams.append("caste", params.caste)
        if (params.sect) queryParams.append("sect", params.sect)
        if (params.marital_status) queryParams.append("marital_status", params.marital_status)
        if (params.state) queryParams.append("state", params.state)
        if (params.age_tolerance !== undefined) queryParams.append("age_tolerance", params.age_tolerance.toString())

        // Add age range only if both values are provided
        if (params.age_range) {
          queryParams.append("min_age", params.age_range[0].toString())
          queryParams.append("max_age", params.age_range[1].toString())
        }

        queryParams.append("top_k", "10")
        url = `${API_BASE_URL}/match?${queryParams.toString()}`
        console.log("[v0] Fetching matches from:", url)
      }

      const response = await fetch(url, {
        method: "GET",
        headers: {
          "Content-Type": "application/json",
        },
      })

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}))
        throw new Error(errorData.detail || `API error: ${response.status}`)
      }

      const data = await response.json()
      console.log("[v0] Matches received:", data.results?.length || 0)
      setMatches(data.results || [])
      setAllFilteredProfiles(data.results || [])
      setTotalCandidates(data.candidates || 0)
      setIsPersonalized(data.personalized || false)
      
      // Store pipeline data if available
      if (data.advanced_pipeline && data.stage_times) {
        setPipelineData({
          stageTimes: data.stage_times,
          userCluster: data.user_cluster,
          clusterSize: data.cluster_size,
          behaviorDataPoints: data.behavior_data_points,
        })
      } else {
        setPipelineData(null)
      }
      
      // Reset profile selection when new search is performed
      setSelectedProfiles([])
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : "An error occurred while fetching matches"
      console.error("[v0] Search error:", errorMessage)
      setError(errorMessage)
      setMatches([])
    } finally {
      setLoading(false)
    }
  }

  const handleClear = () => {
    setSearchParams({})
    setMatches([])
    setError(null)
    setIsPersonalized(false)
    setPipelineData(null)
    setSelectedProfiles([])
    setAllFilteredProfiles([])
  }

  const handleProfileClick = (profile: any) => {
    setSelectedProfile(profile)
    setIsModalOpen(true)
    if (currentUserId) {
      trackProfileView(profile._id, 0, "click")
    }
  }

  const handleRemoveFilter = (key: string) => {
    const updatedParams = { ...searchParams }
    delete updatedParams[key as keyof SearchParams]
    setSearchParams(updatedParams)
  }

  const getActiveFilters = () => {
    const filters: Array<{ key: string; label: string; value: string | number | boolean }> = []
    
    if (searchParams.gender) filters.push({ key: "gender", label: "Gender", value: searchParams.gender })
    if (searchParams.caste) filters.push({ key: "caste", label: "Caste", value: searchParams.caste })
    if (searchParams.sect) filters.push({ key: "sect", label: "Sect", value: searchParams.sect })
    if (searchParams.marital_status) filters.push({ key: "marital_status", label: "Marital Status", value: searchParams.marital_status })
    if (searchParams.state) filters.push({ key: "state", label: "State", value: searchParams.state })
    if (searchParams.age_range) filters.push({ key: "age_range", label: "Age Range", value: `${searchParams.age_range[0]}-${searchParams.age_range[1]}` })
    
    return filters
  }

  const topMatches = matches.slice(0, 2)
  const allCandidates = matches.slice(0, 10)

  return (
    <div className="min-h-screen bg-background text-foreground">
      {/* Header */}
      <header className="sticky top-0 z-50 border-b border-border bg-background/80 backdrop-blur-md transition-smooth">
        <div className="flex items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex items-center justify-center w-10 h-10 rounded-lg bg-accent/10 border border-accent/20">
              <Heart className="w-5 h-5 text-accent" />
            </div>
            <h1 className="text-2xl font-bold tracking-tight">MatriAI</h1>
          </div>
          <HealthBadge apiUrl={API_BASE_URL} />
        </div>
      </header>

      {/* Main Content */}
      <div className="flex h-[calc(100vh-73px)]">
        {/* Left Sidebar - Search Preferences */}
        <aside className="w-80 border-r border-border bg-card/50 overflow-y-auto">
          <SearchPreferencesForm onSearch={handleSearch} onClear={handleClear} apiUrl={API_BASE_URL} />
        </aside>

        {/* Center - Match Results */}
        <main className="flex-1 overflow-y-auto">
          <div className="p-6 space-y-6">
            {/* Error State */}
            {error && (
              <div className="flex items-center gap-3 p-4 rounded-lg bg-destructive/10 border border-destructive/20 text-destructive animate-fadeInUp">
                <AlertCircle className="w-5 h-5 flex-shrink-0" />
                <p className="text-sm">{error}</p>
              </div>
            )}

            {/* Loading State */}
            {loading && (
              <div className="flex flex-col items-center justify-center py-16 gap-4">
                <div className="relative w-12 h-12">
                  <Loader2 className="w-12 h-12 text-accent animate-spin" />
                </div>
                <p className="text-muted-foreground">Finding your perfect matches...</p>
              </div>
            )}

            {/* Empty State */}
            {!loading && matches.length === 0 && !error && (
              <div className="flex flex-col items-center justify-center py-16 gap-4">
                <div className="w-16 h-16 rounded-full bg-muted/30 flex items-center justify-center">
                  <Users className="w-8 h-8 text-muted-foreground" />
                </div>
                <div className="text-center">
                  <p className="text-lg font-medium">No matches yet</p>
                  <p className="text-sm text-muted-foreground">Adjust your preferences to find compatible matches</p>
                </div>
              </div>
            )}

            {/* Match Results */}
            {!loading && topMatches.length > 0 && (
              <>
                {/* Analytics Panel */}
                {currentUserId && <AnalyticsPanel userId={currentUserId} apiUrl={API_BASE_URL} />}

                {/* Pipeline Indicator */}
                {pipelineData && (
                  <PipelineIndicator
                    stageTimes={pipelineData.stageTimes}
                    userCluster={pipelineData.userCluster}
                    clusterSize={pipelineData.clusterSize}
                    behaviorDataPoints={pipelineData.behaviorDataPoints}
                  />
                )}

                {/* Active Filters */}
                {getActiveFilters().length > 0 && (
                  <div className="space-y-2">
                    <h3 className="text-sm font-medium text-muted-foreground">Active Filters</h3>
                    <ActiveFilters filters={getActiveFilters()} onRemove={handleRemoveFilter} />
                  </div>
                )}

                {/* Profile Selection & Comparison */}
                {allFilteredProfiles.length > 0 && (
                  <>
                    <ProfileDropdown
                      profiles={allFilteredProfiles}
                      selectedProfiles={selectedProfiles}
                      onSelectionChange={setSelectedProfiles}
                      maxSelection={3}
                    />
                    {selectedProfiles.length > 0 && (
                      <ProfileComparison profiles={allFilteredProfiles} selectedIds={selectedProfiles} />
                    )}
                  </>
                )}

                {/* Top Matches Comparison */}
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Search className="w-5 h-5 text-accent" />
                      <h2 className="text-lg font-semibold">Top Matches</h2>
                      <span className="text-sm text-muted-foreground">({totalCandidates} candidates)</span>
                    </div>
                    {isPersonalized && (
                      <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-accent/10 border border-accent/30">
                        <div className="w-2 h-2 rounded-full bg-accent animate-pulse"></div>
                        <span className="text-xs font-medium text-accent">Personalized Results</span>
                      </div>
                    )}
                  </div>

                  <div className="grid grid-cols-2 gap-4">
                    {topMatches.map((match, idx) => (
                      <div key={match._id} onClick={() => handleProfileClick(match)} className="cursor-pointer">
                        <MatchCard
                          match={match}
                          rank={idx + 1}
                          isTop={idx === 0}
                          onView={handleProfileView}
                          onLeave={handleProfileLeave}
                        />
                      </div>
                    ))}
                  </div>
                </div>
              </>
            )}
          </div>
        </main>

        {/* Right Sidebar - Smart Suggestions */}
        {!loading && currentUserId && (
          <SuggestionsSidebar 
            userId={currentUserId} 
            apiUrl={API_BASE_URL} 
            onProfileClick={handleProfileClick}
            refreshKey={matches.length}
            currentMatches={matches}
          />
        )}
      </div>

      {/* Profile Modal */}
      <ProfileModal profile={selectedProfile} isOpen={isModalOpen} onClose={() => setIsModalOpen(false)} />
    </div>
  )
}
